<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageHeader>
			<template #left>
				<ViewTitle title="Sales" />
			</template>
			<template #right>
				<template v-if="canEdit && editing">
					<Dropdown :options="addOptions">
						<Button label="Card" icon-left="plus" />
					</Dropdown>
					<Button label="Reset to Default" icon-left="rotate-ccw" :loading="saving" @click="resetCards" />
					<Button label="Cancel" @click="cancelEdit" />
					<Button variant="solid" label="Save" :loading="saving" @click="saveCards" />
				</template>
				<template v-else>
					<Button
						v-if="canEdit"
						variant="ghost"
						icon="edit-2"
						@click="startEdit"
					/>
					<Button
						v-if="session.canWriteBookings"
						variant="solid"
						label="Create"
						icon-left="plus"
						@click="$router.push('/sales/new')"
					/>
				</template>
			</template>
		</PageHeader>

		<div
			v-if="error"
			class="mx-5 rounded-lg border border-outline-red-1 bg-surface-red-1 px-4 py-3 text-sm text-ink-red-4"
		>
			{{ error }}
		</div>

		<div
			v-if="loading && !cards.length"
			class="text-sm text-ink-gray-5"
		>
			Loading…
		</div>

		<StatusCardGrid
			:items="items"
			:editing="editing"
			@layout="onLayout"
			@remove="removeCard"
		/>

		<ListControls
			v-model:filters="listFilters"
			v-model:visible="visibleKeys"
			v-model:sort="sortBy"
			v-model:group-by="groupBy"
			:view="view"
			:fields="quickFields"
			:docfields="orderFields"
			:columns="columns"
			:sort-fields="sortFields"
			:group-fields="groupFields"
			:loading="loading"
			@refresh="load"
		/>

		<KanbanBoard
			v-if="view === 'kanban'"
			:rows="displayOrders"
			:field="groupBy"
			:options="activeGroupOptions"
			title-field="customer"
			:lines="['name', 'status', 'total']"
			:to="(row) => ({ name: 'SaleDetail', params: { name: row.name } })"
			@move="moveCard"
		/>
		<ListView
			v-else
			class="flex-1 px-5"
			row-key="name"
			:columns="shownColumns"
			:rows="view === 'group_by' ? groupedRows : displayOrders"
			:options="{
				selectable: false,
				getRowRoute: (row) => ({ name: 'SaleDetail', params: { name: row.name } }),
				emptyState: { title: 'No sales orders', description: 'Nothing matches this company and filter.' },
			}"
		/>
		<Dialog :open="formOpen" size="7xl" @update:open="onDialog">
			<template #body>
				<div class="portal-form-dialog bg-surface-elevation-1 px-4 pb-6 pt-5 sm:px-6">
					<div class="mb-5 flex items-center justify-between gap-3">
						<h3 class="text-2xl-semibold leading-6 text-ink-gray-9">New Sale</h3>
						<Button variant="ghost" icon="x" @click="closeForm" />
					</div>
					<router-view />
				</div>
			</template>
		</Dialog>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, Dialog, Dropdown, ListView, call } from 'frappe-ui'
import { notifyError } from '@/utils/notify'
import KanbanBoard from '@/components/KanbanBoard.vue'
import ListControls from '@/components/ListControls.vue'
import PageHeader from '@/components/PageHeader.vue'
import ViewTitle from '@/components/ViewTitle.vue'
import StatusCardGrid from '@/components/StatusCardGrid.vue'
import { usePageCards } from '@/composables/pageCards'
import { toFrappeFilters } from '@/utils/filters'
import { groupRows, usePortalView } from '@/utils/view'
import { sessionStore } from '../stores/session'
import { useCompanyStore } from '../stores/company'

const route = useRoute()
const router = useRouter()
const { view } = usePortalView()
const session = sessionStore()
const canEdit = computed(() =>
	session.roles.some((role) => ['System Manager', 'Event Manager'].includes(role)),
)
const formOpen = computed(() => route.name === 'SaleNew')

function closeForm() {
	router.push({ name: 'Sales' })
}

function onDialog(open) {
	if (!open && formOpen.value) closeForm()
}
const companyStore = useCompanyStore()
const loading = ref(false)
const error = ref('')
const cards = ref([])
const orders = ref([])
const company = ref('')
const listFilters = ref({})
const sortBy = ref('')
const groupBy = ref('status')
const quickFields = [
	{ fieldname: 'customer', label: 'Customer', fieldtype: 'Data' },
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options:
			'Draft\nOn Hold\nTo Pay\nTo Deliver and Bill\nTo Bill\nTo Deliver\nCompleted\nCancelled\nClosed',
	},
]
const columns = [
	{ key: 'name', label: 'Order', width: '12rem' },
	{ key: 'customer', label: 'Customer', width: '14rem' },
	{ key: 'status', label: 'Status', width: '12rem' },
	{ key: 'total', label: 'Total', width: '10rem' },
	{ key: 'billed', label: 'Billed', width: '8rem' },
	{ key: 'delivered', label: 'Delivered', width: '8rem' },
]
const visibleKeys = ref(columns.map((column) => column.key))
const shownColumns = computed(() =>
	columns.filter((column) => !column.label || visibleKeys.value.includes(column.key)),
)
const groupFields = [
	{
		fieldname: 'status',
		label: 'Status',
		options:
			'Draft\nOn Hold\nTo Pay\nTo Deliver and Bill\nTo Bill\nTo Deliver\nCompleted\nCancelled\nClosed',
	},
]
const activeGroupOptions = computed(
	() => groupFields.find((field) => field.fieldname === groupBy.value)?.options || '',
)
const groupedRows = computed(() =>
	groupRows(displayOrders.value, groupBy.value, activeGroupOptions.value),
)
const sortFields = [
	{ fieldname: 'name', label: 'Order' },
	{ fieldname: 'customer', label: 'Customer' },
	{ fieldname: 'status', label: 'Status' },
	{ fieldname: 'grand_total', label: 'Total' },
	{ fieldname: 'transaction_date', label: 'Date' },
]
const orderFields = [
	{ fieldname: 'name', label: 'Order', fieldtype: 'Data' },
	{ fieldname: 'customer', label: 'Customer', fieldtype: 'Link', options: 'Customer' },
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options:
			'Draft\nOn Hold\nTo Pay\nTo Deliver and Bill\nTo Bill\nTo Deliver\nCompleted\nCancelled\nClosed',
	},
	{ fieldname: 'grand_total', label: 'Total', fieldtype: 'Float' },
	{ fieldname: 'transaction_date', label: 'Date', fieldtype: 'Data' },
]
const {
	items,
	editing,
	saving,
	addOptions,
	loadLayout,
	startEdit,
	removeCard,
	onLayout,
	cancelEdit,
	saveCards,
	resetCards,
} = usePageCards('sales', cards)

const displayOrders = computed(() => {
	const rows = [...orders.value]
	if (sortBy.value) {
		const [field, direction] = sortBy.value.split(' ')
		rows.sort((a, b) => {
			const left = a[field] ?? ''
			const right = b[field] ?? ''
			if (left < right) return direction === 'asc' ? -1 : 1
			if (left > right) return direction === 'asc' ? 1 : -1
			return 0
		})
	}
	return rows.map((row) => ({
		...row,
		customer: row.customer || '—',
		total: formatMoney(row.grand_total, row.currency),
		billed: pct(row.per_billed),
		delivered: pct(row.per_delivered),
	}))
})

function pct(v) {
	return `${Number(v || 0).toFixed(0)}%`
}

function formatMoney(amount, currency) {
	const cur = currency || companyStore.currencyForCompany(company.value) || 'USD'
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

async function moveCard({ name, value }) {
	try {
		await call('frappe.client.set_value', {
			doctype: 'Sales Order',
			name,
			fieldname: groupBy.value,
			value,
		})
		await load()
	} catch (e) {
		notifyError(e, 'Could not update the sales order')
	}
}

async function load() {
	loading.value = true
	error.value = ''
	try {
		if (!companyStore.companies.length) await companyStore.refresh()
		if (!company.value) {
			company.value = companyStore.company || companyStore.companies[0]?.name || ''
		}
		const data = await call('event_bookings.portal.commerce.get_sales_overview', {
			company: company.value || undefined,
			filters: toFrappeFilters(listFilters.value),
		})
		cards.value = data.cards || []
		orders.value = data.orders || []
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || 'Could not load sales'
	} finally {
		loading.value = false
	}
}

watch(company, () => {
	if (!loading.value) load()
})
watch(listFilters, () => {
	if (!loading.value) load()
}, { deep: true })

onMounted(() => {
	load()
	loadLayout()
})
</script>
