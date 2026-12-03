<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageHeader>
			<template #left>
				<ViewTitle title="Leads" />
			</template>
			<template #right>
				<Button
					v-if="session.canWriteBookings"
					variant="solid"
					label="Create"
					icon-left="plus"
					@click="openForm"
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
			:docfields="leadFields"
			:columns="columns"
			:sort-fields="sortFields"
			:group-fields="groupFields"
			:loading="leads.list.loading"
			@refresh="leads.reload()"
		/>

		<Dialog v-model:open="showForm" size="7xl">
			<template #body>
				<div class="portal-form-dialog bg-surface-elevation-1 px-4 pb-6 pt-5 sm:px-6">
					<div class="mb-5 flex items-center justify-between gap-3">
						<h3 class="text-2xl-semibold leading-6 text-ink-gray-9">
							{{ leadForm?.customizing ? 'Edit Quick Entry Layout' : 'Create Lead' }}
						</h3>
						<div class="flex items-center gap-1">
							<Button
								v-if="leadForm?.canEdit && !leadForm?.customizing"
								variant="ghost"
								icon="edit-2"
								@click="leadForm.startCustomize()"
							/>
							<Button
								variant="ghost"
								icon="x"
								@click="leadForm?.customizing ? leadForm.cancelCustomize() : (showForm = false)"
							/>
						</div>
					</div>
					<div v-if="leadForm?.customizing" class="mb-4 flex items-center justify-between gap-2">
						<Button
							:label="leadForm.preview ? 'Hide Preview' : 'Show Preview'"
							@click="leadForm.preview = !leadForm.preview"
						/>
						<div class="flex gap-2">
							<Button label="Reset" @click="leadForm.resetLayout()" />
							<Button
								variant="solid"
								label="Save"
								:loading="leadForm.layoutSaving"
								@click="leadForm.saveLayout()"
							/>
						</div>
					</div>
					<DocForm
						ref="leadForm"
						v-model="form"
						doctype="Lead"
						:show-tables="false"
						hide-toolbar
					/>
				</div>
				<div v-if="!leadForm?.customizing" class="px-4 pb-7 pt-4 sm:px-6">
					<div class="flex justify-end">
						<Button variant="solid" label="Create" :loading="saving" @click="createLead" />
					</div>
				</div>
			</template>
		</Dialog>

		<KanbanBoard
			v-if="view === 'kanban'"
			:rows="rows"
			:field="groupBy"
			:options="activeGroupOptions"
			title-field="lead_name"
			:lines="['email_id', 'mobile_no', 'status']"
			@move="moveCard"
		/>
		<ListView
			v-else
			class="flex-1 px-5"
			row-key="name"
			:columns="shownColumns"
			:rows="view === 'group_by' ? groupedRows : rows"
			:options="{
				selectable: false,
				emptyState: { title: 'No leads', description: 'Create a lead, then quote them.' },
			}"
		>
			<template #cell="{ column, row, item }">
				<router-link
					v-if="column.key === 'quote'"
					:to="{ name: 'QuotationNew', query: { quotation_to: 'Lead', party_name: row.name } }"
					class="text-ink-gray-8 hover:underline"
				>
					Quote
				</router-link>
				<span v-else>{{ item || '—' }}</span>
			</template>
		</ListView>
	</div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Button, Dialog, ListView, call, createListResource } from 'frappe-ui'
import { notifyError, notifySuccess } from '@/utils/notify'
import DocForm from '@/components/DocForm.vue'
import KanbanBoard from '@/components/KanbanBoard.vue'
import ListControls from '@/components/ListControls.vue'
import PageHeader from '@/components/PageHeader.vue'
import ViewTitle from '@/components/ViewTitle.vue'
import { toFrappeFilters } from '@/utils/filters'
import { groupRows, usePortalView } from '@/utils/view'
import { sessionStore } from '../stores/session'

const session = sessionStore()
const { view } = usePortalView()
const listFilters = ref({})
const sortBy = ref('')
const groupBy = ref('status')
const quickFields = [
	{ fieldname: 'lead_name', label: 'Full Name', fieldtype: 'Data' },
	{ fieldname: 'email_id', label: 'Email', fieldtype: 'Data' },
	{ fieldname: 'company_name', label: 'Organization', fieldtype: 'Data' },
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options: 'Lead\nOpen\nReplied\nOpportunity\nQuotation\nLost\nInterested\nConverted',
	},
	{ fieldname: 'source', label: 'Source', fieldtype: 'Data' },
]
const columns = [
	{ key: 'lead_name', label: 'Lead', width: '16rem' },
	{ key: 'status', label: 'Status', width: '10rem' },
	{ key: 'email_id', label: 'Email', width: '14rem' },
	{ key: 'mobile_no', label: 'Mobile', width: '10rem' },
	{ key: 'quote', label: '', width: '6rem' },
]
const visibleKeys = ref(columns.map((column) => column.key))
const shownColumns = computed(() =>
	columns.filter((column) => !column.label || visibleKeys.value.includes(column.key)),
)
const groupFields = [
	{
		fieldname: 'status',
		label: 'Status',
		options: 'Lead\nOpen\nReplied\nOpportunity\nQuotation\nLost\nInterested\nConverted',
	},
	{ fieldname: 'source', label: 'Source' },
]
const activeGroupOptions = computed(
	() => groupFields.find((field) => field.fieldname === groupBy.value)?.options || '',
)
const groupedRows = computed(() => groupRows(rows.value, groupBy.value, activeGroupOptions.value))
const sortFields = [
	{ fieldname: 'lead_name', label: 'Full Name' },
	{ fieldname: 'email_id', label: 'Email' },
	{ fieldname: 'status', label: 'Status' },
	{ fieldname: 'modified', label: 'Modified' },
]
const leadFields = [
	{ fieldname: 'lead_name', label: 'Lead Name', fieldtype: 'Data' },
	{ fieldname: 'email_id', label: 'Email', fieldtype: 'Data' },
	{ fieldname: 'mobile_no', label: 'Mobile', fieldtype: 'Data' },
	{ fieldname: 'company_name', label: 'Organization', fieldtype: 'Data' },
	{
		fieldname: 'status',
		label: 'Status',
		fieldtype: 'Select',
		options: 'Lead\nOpen\nReplied\nOpportunity\nQuotation\nLost\nInterested\nConverted\nDo Not Contact',
	},
	{ fieldname: 'source', label: 'Source', fieldtype: 'Link', options: 'Lead Source' },
	{ fieldname: 'company', label: 'Company', fieldtype: 'Link', options: 'Company' },
]
const leadForm = ref(null)
const showForm = ref(false)
const saving = ref(false)
const form = reactive({ lead_name: '', email_id: '', mobile_no: '' })

const leads = createListResource({
	doctype: 'Lead',
	fields: ['name', 'lead_name', 'status', 'email_id', 'mobile_no', 'source', 'company_name'],
	orderBy: 'modified desc',
	pageLength: 50,
	auto: true,
})

const rows = computed(() => leads.data || [])

watch(sortBy, (order) => {
	leads.orderBy = order || 'modified desc'
	leads.reload()
})

watch(
	listFilters,
	() => {
		leads.filters = toFrappeFilters(listFilters.value)
		leads.start = 0
		leads.reload()
	},
	{ deep: true },
)

async function moveCard({ name, value }) {
	try {
		await call('frappe.client.set_value', {
			doctype: 'Lead',
			name,
			fieldname: groupBy.value,
			value,
		})
		await leads.reload()
	} catch (e) {
		notifyError(e, 'Could not update the lead')
	}
}

function openForm() {
	form.lead_name = ''
	form.email_id = ''
	form.mobile_no = ''
	form.company = ''
	form.source = ''
	form.status = ''
	showForm.value = true
}

async function createLead() {
	saving.value = true
	try {
		await call('event_bookings.portal.api.create_lead', {
			lead_name: form.lead_name,
			email_id: form.email_id,
			mobile_no: form.mobile_no,
			company: form.company,
			fields: { ...form },
		})
		form.lead_name = ''
		form.email_id = ''
		form.mobile_no = ''
		showForm.value = false
		notifySuccess('Lead created')
		await leads.reload()
	} catch (e) {
		notifyError(e, 'Could not create lead')
	} finally {
		saving.value = false
	}
}
</script>
