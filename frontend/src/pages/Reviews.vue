<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageHeader>
			<template #left>
				<ViewTitle title="Reviews" />
			</template>
		</PageHeader>
		<ListControls
			v-model:filters="listFilters"
			v-model:group-by="groupBy"
			:view="view"
			:fields="quickFields"
			:group-fields="groupFields"
			:loading="loading"
			@refresh="load"
		/>

		<div
			v-if="error"
			class="mx-5 rounded-lg border border-outline-red-1 bg-surface-red-1 px-4 py-3 text-sm text-ink-red-4"
		>
			{{ error }}
		</div>

		<div
			v-if="loading"
			class="mx-5 rounded-xl border border-outline-gray-2 bg-surface-elevation-1 p-6 text-sm text-ink-gray-5"
		>
			Loading…
		</div>
		<div
			v-else-if="!rows.length && view === 'list'"
			class="mx-5 rounded-xl border border-outline-gray-2 bg-surface-elevation-1 p-6 text-sm text-ink-gray-5"
		>
			No reviews for this company yet.
		</div>
		<KanbanBoard
			v-else-if="view === 'kanban'"
			:rows="rows"
			field="review_status"
			options="Submitted\nApproved\nRejected"
			title-field="reviewer_name"
			:lines="['rating', 'review_status']"
			@move="moveReview"
		/>
		<div v-else class="space-y-5 px-5 pb-5">
			<section v-for="group in reviewGroups" :key="group.group" class="space-y-3">
				<h3 v-if="view === 'group_by'" class="text-base font-medium text-ink-gray-8">
					{{ group.group }}
					<span class="text-ink-gray-5">({{ group.rows.length }})</span>
				</h3>
			<article
				v-for="row in group.rows"
				:key="row.name"
				class="rounded-xl border border-outline-gray-2 bg-surface-elevation-1 p-4"
			>
				<div class="flex flex-wrap items-start justify-between gap-2">
					<div>
						<p class="font-medium text-ink-gray-9">
							{{ row.reviewer_name || 'Anonymous' }}
							<span class="text-ink-amber-3">{{ '★'.repeat(Number(row.rating) || 0) }}</span>
						</p>
						<p class="mt-1 text-xs text-ink-gray-5">
							{{ row.name }} · {{ row.submitted_via }} · {{ row.review_status }}
							<span v-if="row.is_published"> · Published</span>
						</p>
					</div>
					<div
						v-if="canModerate && row.review_status === 'Submitted'"
						class="flex gap-2"
					>
						<Button
							variant="solid"
							:loading="busy === row.name + 'Approved'"
							@click="setStatus(row, 'Approved')"
						>
							Approve
						</Button>
						<Button
							variant="subtle"
							:loading="busy === row.name + 'Rejected'"
							@click="setStatus(row, 'Rejected')"
						>
							Reject
						</Button>
					</div>
				</div>
				<p v-if="row.review_text" class="mt-3 whitespace-pre-wrap text-sm text-ink-gray-7">
					{{ row.review_text }}
				</p>
				<div class="mt-3 flex flex-wrap items-center gap-3 text-sm">
					<router-link
						v-if="row.event_booking"
						:to="`/bookings/${row.event_booking}`"
						class="text-ink-gray-9 underline"
					>
						{{ row.event_booking }}
					</router-link>
					<template v-else-if="canModerate && bookingField">
						<DocField
							class="min-w-56"
							:field="bookingField"
							:model="linkModel(row.name)"
						/>
						<Button variant="subtle" label="Link" @click="linkBooking(row)" />
					</template>
					<span v-else class="text-ink-gray-5">No booking linked</span>
				</div>
			</article>
			</section>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { Button, call } from 'frappe-ui'
import { notifyError, notifySuccess } from '@/utils/notify'
import DocField from '@/components/DocField.vue'
import KanbanBoard from '@/components/KanbanBoard.vue'
import ListControls from '@/components/ListControls.vue'
import PageHeader from '@/components/PageHeader.vue'
import ViewTitle from '@/components/ViewTitle.vue'
import { groupRows, usePortalView } from '@/utils/view'
import { sessionStore } from '../stores/session'
import { useCompanyStore } from '../stores/company'

const session = sessionStore()
const { view } = usePortalView()
const groupBy = ref('review_status')
const groupFields = [
	{
		fieldname: 'review_status',
		label: 'Status',
		options: 'Submitted\nApproved\nRejected',
	},
]
const reviewGroups = computed(() =>
	view.value === 'group_by'
		? groupRows(rows.value, groupBy.value, 'Submitted\nApproved\nRejected')
		: [{ group: 'All', rows: rows.value }],
)
const companyStore = useCompanyStore()
const canModerate = computed(() =>
	session.roles.some((r) => ['System Manager', 'Event Manager'].includes(r)),
)

const rows = ref([])
const bookingField = ref(null)
const linkModels = reactive({})

function linkModel(name) {
	if (!linkModels[name]) linkModels[name] = { event_booking: '' }
	return linkModels[name]
}
const quickFields = [
	{
		fieldname: 'review_status',
		label: 'Status',
		fieldtype: 'Select',
		options: 'Submitted\nApproved\nRejected',
	},
]
const loading = ref(false)
const error = ref('')
const listFilters = ref({})
const busy = ref('')
async function load() {
	loading.value = true
	error.value = ''
	try {
		if (!companyStore.companies.length) await companyStore.refresh()
		const data = await call('event_bookings.portal.settings.get_reviews', {
			company: companyStore.company || undefined,
			status: listFilters.value.review_status?.[1] || undefined,
		})
		rows.value = data.reviews || []
		if (!bookingField.value) {
			const layout = await call('event_bookings.portal.form_layout.get_form_layout', {
				doctype: 'Booking Review',
			})
			bookingField.value = layout.sections
				.flatMap((section) => section.columns.flatMap((column) => column.fields))
				.find((field) => field.fieldname === 'event_booking')
		}
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || 'Could not load reviews'
	} finally {
		loading.value = false
	}
}

function moveReview({ name, value }) {
	const row = rows.value.find((item) => item.name === name)
	if (row) setStatus(row, value)
}

async function setStatus(row, status) {
	busy.value = row.name + status
	try {
		const result = await call('event_bookings.portal.settings.set_review_status', {
			name: row.name,
			status,
		})
		row.review_status = result.review_status
		row.is_published = result.is_published
		notifySuccess(`Review ${status.toLowerCase()}`)
	} catch (e) {
		notifyError(e, 'Update failed')
	} finally {
		busy.value = ''
	}
}

async function linkBooking(row) {
	const event_booking = linkModel(row.name).event_booking
	if (!event_booking) return
	try {
		const result = await call('event_bookings.portal.settings.link_review_booking', {
			name: row.name,
			event_booking,
		})
		row.event_booking = result.event_booking
		notifySuccess('Booking linked')
	} catch (e) {
		notifyError(e, 'Link failed')
	}
}

watch(listFilters, () => {
	if (!loading.value) load()
}, { deep: true })

onMounted(load)
</script>
