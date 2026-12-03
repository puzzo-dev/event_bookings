<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageHeader>
			<template #left>
				<ViewTitle title="Bookings" />
			</template>
			<template #right>
				<Button
					v-if="session.canWriteBookings"
					variant="solid"
					label="From quotation"
					@click="$router.push('/quotations')"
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
			:docfields="bookingFields"
			:columns="columns"
			:sort-fields="sortFields"
			:group-fields="groupFields"
			:loading="bookings.list.loading"
			@refresh="bookings.reload()"
		/>
		<KanbanBoard
			v-if="view === 'kanban'"
			:rows="displayRows"
			:field="groupBy"
			:options="activeGroupOptions"
			title-field="event_name"
			:lines="['customer', 'status', 'event_date']"
			:to="(row) => ({ name: 'BookingDetail', params: { name: row.name } })"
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
				getRowRoute: (row) => ({ name: 'BookingDetail', params: { name: row.name } }),
				emptyState: { title: 'No bookings', description: 'Submit a quotation, then create a booking.' },
			}"
		/>
		<Dialog :open="formOpen" size="7xl" @update:open="onDialog">
			<template #body>
				<div class="portal-form-dialog bg-surface-elevation-1 px-4 pb-6 pt-5 sm:px-6">
					<div class="mb-5 flex items-center justify-between gap-3">
						<h3 class="text-2xl-semibold leading-6 text-ink-gray-9">New Booking</h3>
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
import { groupRows, usePortalView } from '@/utils/view'
import { toFrappeFilters } from '@/utils/filters'
import { sessionStore } from '../stores/session'

const route = useRoute()
const router = useRouter()
const { view } = usePortalView()
const session = sessionStore()
const formOpen = computed(() => route.name === 'BookingNew')

function closeForm() {
	router.push({ name: 'Bookings' })
}

function onDialog(open) {
	if (!open && formOpen.value) closeForm()
}
const listFilters = ref({})
const sortBy = ref('')
const groupBy = ref('status')
const quickFields = [
	{ fieldname: 'event_name', label: 'Event', fieldtype: 'Data' },
	{ fieldname: 'customer', label: 'Customer', fieldtype: 'Data' },
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options: 'New\nQuoted\nInvoiced\nConfirmed\nPaid\nExecuted\nCancelled',
	},
]
const columns = [
	{ key: 'event_name', label: 'Event', width: '16rem' },
	{ key: 'customer', label: 'Customer', width: '12rem' },
	{ key: 'status', label: 'Status', width: '10rem' },
	{ key: 'quotation', label: 'Quotation', width: '12rem' },
	{ key: 'event_date', label: 'Date', width: '10rem' },
]
const visibleKeys = ref(columns.map((column) => column.key))
const shownColumns = computed(() =>
	columns.filter((column) => !column.label || visibleKeys.value.includes(column.key)),
)
const groupFields = [
	{
		fieldname: 'status',
		label: 'Status',
		options: 'New\nQuoted\nInvoiced\nConfirmed\nPaid\nExecuted\nCancelled',
	},
]
const activeGroupOptions = computed(
	() => groupFields.find((field) => field.fieldname === groupBy.value)?.options || '',
)
const groupedRows = computed(() =>
	groupRows(displayRows.value, groupBy.value, activeGroupOptions.value),
)
const sortFields = [
	{ fieldname: 'event_name', label: 'Event' },
	{ fieldname: 'customer', label: 'Customer' },
	{ fieldname: 'status', label: 'Status' },
	{ fieldname: 'event_date', label: 'Date' },
]
const bookingFields = [
	{ fieldname: 'event_name', label: 'Event', fieldtype: 'Data' },
	{ fieldname: 'customer', label: 'Customer', fieldtype: 'Link', options: 'Customer' },
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options: 'New\nQuoted\nInvoiced\nConfirmed\nPaid\nExecuted\nCancelled',
	},
	{ fieldname: 'company', label: 'Company', fieldtype: 'Link', options: 'Company' },
	{ fieldname: 'quotation', label: 'Quotation', fieldtype: 'Link', options: 'Quotation' },
]

const bookings = createListResource({
	doctype: 'Event Booking',
	fields: [
		'name',
		'event_name',
		'customer',
		'status',
		'quotation',
		'event_date',
	],
	orderBy: 'modified desc',
	pageLength: 50,
	auto: true,
})

const rows = computed(() => bookings.data || [])
const displayRows = computed(() =>
	rows.value.map((row) => ({
		...row,
		event_name: row.event_name || row.name,
		customer: row.customer || '—',
		quotation: row.quotation || '—',
		event_date: row.event_date || '—',
	})),
)

async function moveCard({ name, value }) {
	try {
		await call('frappe.client.set_value', {
			doctype: 'Event Booking',
			name,
			fieldname: groupBy.value,
			value,
		})
		await bookings.reload()
	} catch (e) {
		notifyError(e, 'Could not update the booking')
	}
}

watch(sortBy, (order) => {
	bookings.orderBy = order || 'modified desc'
	bookings.reload()
})

watch(
	listFilters,
	() => {
		bookings.filters = toFrappeFilters(listFilters.value)
		bookings.start = 0
		bookings.reload()
	},
	{ deep: true },
)
</script>
