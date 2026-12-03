<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageHeader>
			<template #left>
				<ViewTitle title="Quotations" />
			</template>
			<template #right>
				<Button
					v-if="session.canWriteBookings"
					variant="solid"
					label="Create"
					icon-left="plus"
					@click="$router.push('/quotations/new')"
				/>
			</template>
		</PageHeader>
		<ListControls
			v-model:filters="listFilters"
			v-model:visible="visibleKeys"
			v-model:sort="sortBy"
			v-model:group-by="groupBy"
			:view="view"
			:fields="quickFields"
			:docfields="quotationFields"
			:columns="columns"
			:sort-fields="sortFields"
			:group-fields="groupFields"
			:loading="quotations.list.loading"
			@refresh="quotations.reload()"
		/>
		<KanbanBoard
			v-if="view === 'kanban'"
			:rows="displayRows"
			:field="groupBy"
			:options="activeGroupOptions"
			title-field="party"
			:lines="['status', 'total', 'transaction_date']"
			:to="(row) => ({ name: 'QuotationDetail', params: { name: row.name } })"
			@move="moveCard"
		/>
		<ListView
			v-else
			class="flex-1 px-5"
			row-key="name"
			:columns="shownColumns"
			:rows="view === 'group_by' ? groupedRows : displayRows"
			:options="{
				selectable: false,
				getRowRoute: (row) => ({ name: 'QuotationDetail', params: { name: row.name } }),
				emptyState: { title: 'No quotations', description: 'Quote a lead or a customer.' },
			}"
		/>
		<Dialog :open="formOpen" size="7xl" @update:open="onDialog">
			<template #body>
				<div class="portal-form-dialog bg-surface-elevation-1 px-4 pb-6 pt-5 sm:px-6">
					<div class="mb-5 flex items-center justify-between gap-3">
						<h3 class="text-2xl-semibold leading-6 text-ink-gray-9">New Quotation</h3>
						<Button variant="ghost" icon="x" @click="closeForm" />
					</div>
					<router-view />
				</div>
			</template>
		</Dialog>
	</div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, Dialog, ListView, call, createListResource } from 'frappe-ui'
import { notifyError } from '@/utils/notify'
import KanbanBoard from '@/components/KanbanBoard.vue'
import ListControls from '@/components/ListControls.vue'
import PageHeader from '@/components/PageHeader.vue'
import ViewTitle from '@/components/ViewTitle.vue'
import { toFrappeFilters } from '@/utils/filters'
import { groupRows, usePortalView } from '@/utils/view'
import { sessionStore } from '../stores/session'
import { useCompanyStore } from '../stores/company'

const route = useRoute()
const router = useRouter()
const { view } = usePortalView()
const session = sessionStore()
const formOpen = computed(() => route.name === 'QuotationNew')

function closeForm() {
	router.push({ name: 'Quotations' })
}

function onDialog(open) {
	if (!open && formOpen.value) closeForm()
}
const companyStore = useCompanyStore()
const listFilters = ref({})
const sortBy = ref('')
const groupBy = ref('status')
const quickFields = [
	{ fieldname: 'party_name', label: 'Party', fieldtype: 'Data' },
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options: 'Draft\nOpen\nReplied\nOrdered\nLost\nCancelled\nExpired',
	},
]
const columns = [
	{ key: 'name', label: 'Quotation', width: '12rem' },
	{ key: 'party', label: 'Party', width: '16rem' },
	{ key: 'status', label: 'Status', width: '10rem' },
	{ key: 'total', label: 'Total', width: '10rem' },
	{ key: 'transaction_date', label: 'Date', width: '10rem' },
]
const visibleKeys = ref(columns.map((column) => column.key))
const shownColumns = computed(() =>
	columns.filter((column) => !column.label || visibleKeys.value.includes(column.key)),
)
const groupFields = [
	{
		fieldname: 'status',
		label: 'Status',
		options: 'Draft\nOpen\nReplied\nOrdered\nLost\nCancelled\nExpired',
	},
	{ fieldname: 'quotation_to', label: 'Quotation To', options: 'Lead\nCustomer' },
]
const activeGroupOptions = computed(
	() => groupFields.find((field) => field.fieldname === groupBy.value)?.options || '',
)
const groupedRows = computed(() =>
	groupRows(displayRows.value, groupBy.value, activeGroupOptions.value),
)
const sortFields = [
	{ fieldname: 'party_name', label: 'Party' },
	{ fieldname: 'status', label: 'Status' },
	{ fieldname: 'grand_total', label: 'Total' },
	{ fieldname: 'transaction_date', label: 'Date' },
]
const quotationFields = [
	{ fieldname: 'name', label: 'Quotation', fieldtype: 'Data' },
	{ fieldname: 'party_name', label: 'Party', fieldtype: 'Data' },
	{
		fieldname: 'quotation_to',
		label: 'Quotation To',
		fieldtype: 'Select',
		options: 'Lead\nCustomer',
	},
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options: 'Draft\nOpen\nReplied\nOrdered\nLost\nCancelled\nExpired',
	},
	{ fieldname: 'company', label: 'Company', fieldtype: 'Link', options: 'Company' },
	{ fieldname: 'grand_total', label: 'Total', fieldtype: 'Float' },
]

const quotations = createListResource({
	doctype: 'Quotation',
	fields: [
		'name',
		'quotation_to',
		'party_name',
		'status',
		'grand_total',
		'currency',
		'transaction_date',
	],
	orderBy: 'modified desc',
	pageLength: 50,
	auto: true,
})

const rows = computed(() => quotations.data || [])
const displayRows = computed(() =>
	rows.value.map((row) => ({
		...row,
		party: `${row.quotation_to || ''} · ${row.party_name || ''}`.replace(/^ · | · $/g, ''),
		total: formatMoney(row.grand_total, row.currency),
		transaction_date: row.transaction_date || '—',
	})),
)

watch(sortBy, (order) => {
	quotations.orderBy = order || 'modified desc'
	quotations.reload()
})

watch(
	listFilters,
	() => {
		quotations.filters = toFrappeFilters(listFilters.value)
		quotations.start = 0
		quotations.reload()
	},
	{ deep: true },
)

async function moveCard({ name, value }) {
	try {
		await call('frappe.client.set_value', {
			doctype: 'Quotation',
			name,
			fieldname: groupBy.value,
			value,
		})
		await quotations.reload()
	} catch (e) {
		notifyError(e, 'Could not update the quotation')
	}
}

function formatMoney(amount, currency) {
	const cur = currency || companyStore.currency || 'USD'
	try {
		return new Intl.NumberFormat(undefined, {
			style: 'currency',
			currency: cur,
			maximumFractionDigits: 0,
		}).format(Number(amount || 0))
	} catch {
		return `${cur} ${Number(amount || 0).toLocaleString()}`
	}
}
</script>
