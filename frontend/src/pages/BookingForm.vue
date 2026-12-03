<template>
	<div class="mx-auto max-w-3xl space-y-4">
		<div class="flex items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-gray-900">
					{{ isNew ? 'New Booking from Quotation' : form.event_name || form.name }}
				</h1>
				<p v-if="!isNew" class="mt-1 text-sm text-gray-600">
					{{ form.status }} · {{ form.name }}
				</p>
				<p v-else-if="form.quotation" class="mt-1 text-sm text-gray-600">
					From quotation {{ form.quotation }}
				</p>
			</div>
			<router-link to="/bookings" class="text-sm text-gray-600 hover:underline">
				Back to list
			</router-link>
		</div>

		<div
			v-if="isNew && !form.quotation"
			class="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900"
		>
			Bookings are created from a submitted Quotation.
			<router-link to="/quotations" class="font-medium underline">
				Open quotations
			</router-link>
		</div>

		<div
			v-if="loadError"
			class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
		>
			{{ loadError }}
		</div>

		<form
			v-if="!isNew || form.quotation"
			class="space-y-4 rounded-xl border border-gray-200 bg-white p-4 md:p-6"
			@submit.prevent="save"
		>
			<div class="grid gap-4 sm:grid-cols-2">
				<label class="block text-sm sm:col-span-2">
					<span class="mb-1 block text-gray-700">Event Name</span>
					<input
						v-model="form.event_name"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Customer</span>
					<input
						v-model="form.customer"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						disabled
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Event Type</span>
					<select
						v-model="form.event_type"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					>
						<option disabled value="">Select type</option>
						<option v-for="t in eventTypes" :key="t" :value="t">
							{{ t }}
						</option>
					</select>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Event Date</span>
					<input
						v-model="form.event_date"
						type="date"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Event Time</span>
					<input
						v-model="form.event_time"
						type="time"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Guest Count</span>
					<input
						v-model.number="form.guest_count"
						type="number"
						min="0"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
				</label>
				<label class="block text-sm sm:col-span-2">
					<span class="mb-1 block text-gray-700">Location</span>
					<input
						v-model="form.event_location"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
				</label>
				<label class="block text-sm sm:col-span-2">
					<span class="mb-1 block text-gray-700">Special Requirements</span>
					<textarea
						v-model="form.special_requirements"
						rows="3"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
				</label>
			</div>

			<div
				v-if="saveError"
				class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
			>
				{{ saveError }}
			</div>

			<div class="flex flex-wrap gap-2">
				<Button
					v-if="!readOnly"
					variant="solid"
					:loading="saving"
					type="submit"
				>
					{{ isNew ? 'Create booking' : 'Save booking' }}
				</Button>
				<router-link
					v-if="form.quotation"
					:to="`/quotations/${form.quotation}`"
					class="inline-flex items-center rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
				>
					Quotation {{ form.quotation }}
				</router-link>
			</div>
		</form>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, call } from 'frappe-ui'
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
const saving = ref(false)
const saveError = ref('')
const loadError = ref('')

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
		saveError.value = 'Select a submitted Quotation first.'
		return
	}
	saving.value = true
	saveError.value = ''
	try {
		let data
		if (isNew.value) {
			data = await call('event_bookings.portal.api.create_booking_from_quotation', {
				quotation_name: form.quotation,
				booking: {
					event_name: form.event_name,
					event_type: form.event_type,
					event_date: form.event_date,
					event_time: form.event_time,
					guest_count: form.guest_count,
					event_location: form.event_location,
					special_requirements: form.special_requirements,
					company: form.company || companyStore.company,
				},
			})
			router.replace({ name: 'BookingDetail', params: { name: data.name } })
		} else {
			data = await call('event_bookings.portal.api.save_booking', {
				doc: { ...form },
			})
			Object.assign(form, data)
		}
	} catch (e) {
		saveError.value = e?.messages?.[0] || e?.message || 'Save failed'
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
