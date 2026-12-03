<template>
	<div v-if="isNew" class="space-y-4">
		<div
			v-if="!form.quotation"
			class="rounded-lg border border-outline-amber-1 bg-surface-amber-1 px-4 py-3 text-sm text-ink-amber-3"
		>
			Bookings are created from a submitted Quotation.
			<router-link to="/quotations" class="font-medium underline">Open quotations</router-link>
		</div>
		<div
			v-if="loadError"
			class="rounded-lg border border-outline-red-1 bg-surface-red-1 px-4 py-3 text-sm text-ink-red-4"
		>
			{{ loadError }}
		</div>
		<form
			v-if="form.quotation"
			class="space-y-4 rounded-xl border border-outline-gray-2 bg-surface-elevation-1 p-4 text-ink-gray-8 md:p-6"
			@submit.prevent="save"
		>
			<DocForm v-model="form" doctype="Event Booking" :show-tables="false" :disabled="readOnly" />
			<Button v-if="!readOnly" variant="solid" :loading="saving" type="submit">
				Create booking
			</Button>
		</form>
	</div>

	<RecordView
		v-else
		:crumbs="[
			{ label: 'Bookings', route: { name: 'Bookings' } },
			{ label: form.event_name || form.name || route.params.name },
		]"
		:title="form.event_name || form.name || route.params.name"
		:subtitle="form.name"
		:status="form.status"
		:error="loadError"
		:facts="bookingFacts"
	>
		<template #actions>
			<Button v-if="!readOnly" label="Edit" icon-left="edit-2" @click="editing = true" />
		</template>

		<div class="flex flex-col gap-6">
			<section v-if="form.special_requirements">
				<h3 class="text-sm text-ink-gray-5">Notes</h3>
				<p class="mt-2 whitespace-pre-wrap text-base text-ink-gray-8">
					{{ form.special_requirements }}
				</p>
			</section>
			<section>
				<h3 class="text-sm text-ink-gray-5">Linked documents</h3>
				<div class="mt-3 flex flex-col divide-y divide-outline-gray-1">
					<router-link
						v-if="form.quotation"
						:to="{ name: 'QuotationDetail', params: { name: form.quotation } }"
						class="flex items-center justify-between py-3 text-sm text-ink-gray-9 hover:text-ink-gray-7"
					>
						<span>Quotation</span>
						<span>{{ form.quotation }}</span>
					</router-link>
					<p v-else class="py-3 text-sm text-ink-gray-5">No quotation linked.</p>
				</div>
			</section>
		</div>

		<Dialog v-model:open="editing" size="7xl">
			<template #body>
				<div class="portal-form-dialog bg-surface-elevation-1 px-4 pb-6 pt-5 sm:px-6">
					<div class="mb-5 flex items-center justify-between">
						<h3 class="text-2xl-semibold text-ink-gray-9">Edit booking</h3>
						<Button variant="ghost" icon="x" @click="editing = false" />
					</div>
					<form class="space-y-4" @submit.prevent="save">
						<DocForm v-model="form" doctype="Event Booking" :show-tables="false" />
						<div class="flex justify-end">
							<Button variant="solid" type="submit" :loading="saving">Save</Button>
						</div>
					</form>
				</div>
			</template>
		</Dialog>
	</RecordView>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, Dialog, call } from 'frappe-ui'
import { notifyError, notifySuccess } from '@/utils/notify'
import DocForm from '@/components/DocForm.vue'
import RecordView from '@/components/RecordView.vue'
import { sessionStore } from '../stores/session'
import { useCompanyStore } from '../stores/company'

const route = useRoute()
const router = useRouter()
const session = sessionStore()
const companyStore = useCompanyStore()

const isNew = computed(() => route.name === 'BookingNew')
const readOnly = computed(() => session.isReadOnly)
const form = reactive({
	name: '',
	event_name: '',
	customer: '',
	event_type: '',
	event_date: '',
	event_time: '',
	guest_count: null,
	event_location: '',
	special_requirements: '',
	status: '',
	quotation: '',
	company: '',
})

const eventTypes = ref([])
const eventTypeOptions = computed(() =>
	eventTypes.value.map((t) => ({ label: t, value: t })),
)
const saving = ref(false)
const editing = ref(false)
const loadError = ref('')

const bookingFacts = computed(() =>
	[
		{ label: 'Customer', value: form.customer },
		{ label: 'Event type', value: form.event_type },
		{ label: 'Date', value: form.event_date },
		{
			label: 'Time',
			value: [form.event_time, form.event_end_time].filter(Boolean).join(' – '),
		},
		form.guest_count ? { label: 'Guests', value: String(form.guest_count) } : null,
		{ label: 'Location', value: form.event_location },
		{ label: 'Company', value: form.company },
		form.event_planner ? { label: 'Planner', value: form.event_planner } : null,
		form.contact_phone ? { label: 'Phone', value: form.contact_phone } : null,
		form.quotation
			? {
					label: 'Quotation',
					value: form.quotation,
					to: { name: 'QuotationDetail', params: { name: form.quotation } },
				}
			: null,
	].filter(Boolean),
)

async function loadOptions() {
	const types = await call('frappe.client.get_list', {
		doctype: 'Event Type',
		fields: ['name'],
		limit_page_length: 50,
		order_by: 'name asc',
	})
	eventTypes.value = (types || []).map((r) => r.name)
}

async function loadBooking() {
	if (isNew.value) return
	loadError.value = ''
	try {
		const data = await call('event_bookings.portal.api.get_booking', {
			name: route.params.name,
		})
		Object.assign(form, data)
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Could not load booking'
	}
}

async function preloadFromQuotation() {
	const quotation = route.query.quotation
	if (!isNew.value || !quotation) return
	form.quotation = quotation
	try {
		const qt = await call('event_bookings.portal.api.get_quotation', {
			name: quotation,
		})
		form.company = qt.company || companyStore.company || ''
		if (qt.quotation_to === 'Customer') {
			form.customer = qt.party_name
		}
		if (!form.event_name) {
			form.event_name = `Event for ${qt.party_name}`
		}
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Could not load quotation'
	}
}

async function save() {
	if (readOnly.value) return
	if (isNew.value && !form.quotation) {
		notifyError('Select a submitted Quotation first.')
		return
	}
	saving.value = true
	try {
		let data
		if (isNew.value) {
			data = await call('event_bookings.portal.api.create_booking_from_quotation', {
				quotation_name: form.quotation,
				booking: { ...form, company: form.company || companyStore.company },
			})
			router.replace({ name: 'BookingDetail', params: { name: data.name } })
		} else {
			data = await call('event_bookings.portal.api.save_booking', {
				doc: { ...form },
			})
			Object.assign(form, data)
			editing.value = false
			notifySuccess('Booking saved')
		}
	} catch (e) {
		notifyError(e, 'Save failed')
	} finally {
		saving.value = false
	}
}

onMounted(async () => {
	if (!companyStore.companies.length) {
		await companyStore.refresh()
	}
	await loadOptions()
	await preloadFromQuotation()
	await loadBooking()
})
</script>
