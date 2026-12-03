<template>
	<div class="space-y-4">
		<div class="flex flex-wrap items-end justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-gray-900">Reviews</h1>
				<p class="mt-1 text-sm text-gray-600">
					Booking Review rows — approve, reject, or link Google reviews.
				</p>
			</div>
			<select
				v-model="statusFilter"
				class="rounded-md border border-gray-300 px-3 py-2 text-sm"
				@change="load"
			>
				<option value="">All statuses</option>
				<option value="Submitted">Submitted</option>
				<option value="Approved">Approved</option>
				<option value="Rejected">Rejected</option>
			</select>
		</div>

		<div
			v-if="error"
			class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
		>
			{{ error }}
		</div>

		<div
			v-if="loading"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			Loading…
		</div>
		<div
			v-else-if="!rows.length"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			No reviews for this company yet.
		</div>
		<div v-else class="space-y-3">
			<article
				v-for="row in rows"
				:key="row.name"
				class="rounded-xl border border-gray-200 bg-white p-4"
			>
				<div class="flex flex-wrap items-start justify-between gap-2">
					<div>
						<p class="font-medium text-gray-900">
							{{ row.reviewer_name || 'Anonymous' }}
							<span class="text-amber-600">{{ '★'.repeat(Number(row.rating) || 0) }}</span>
						</p>
						<p class="mt-1 text-xs text-gray-500">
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
				<p v-if="row.review_text" class="mt-3 text-sm text-gray-700 whitespace-pre-wrap">
					{{ row.review_text }}
				</p>
				<div class="mt-3 flex flex-wrap items-center gap-3 text-sm">
					<router-link
						v-if="row.event_booking"
						:to="`/bookings/${row.event_booking}`"
						class="text-gray-900 underline"
					>
						{{ row.event_booking }}
					</router-link>
					<template v-else-if="canModerate">
						<input
							v-model="linkDraft[row.name]"
							list="portal-bookings-reviews"
							placeholder="Link Event Booking"
							class="rounded-md border border-gray-300 px-2 py-1 text-sm"
						/>
						<button
							type="button"
							class="text-gray-900 underline"
							@click="linkBooking(row)"
						>
							Link
						</button>
					</template>
					<span v-else class="text-gray-500">No booking linked</span>
				</div>
			</article>
			<datalist id="portal-bookings-reviews">
				<option v-for="b in bookings" :key="b" :value="b" />
			</datalist>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, call } from 'frappe-ui'
import { sessionStore } from '../stores/session'
import { useCompanyStore } from '../stores/company'

const session = sessionStore()
const companyStore = useCompanyStore()
const canModerate = computed(() =>
	session.roles.some((r) => ['System Manager', 'Event Manager'].includes(r)),
)

const rows = ref([])
const bookings = ref([])
const loading = ref(false)
const error = ref('')
const statusFilter = ref('')
const busy = ref('')
const linkDraft = reactive({})

async function load() {
	loading.value = true
	error.value = ''
	try {
		if (!companyStore.companies.length) await companyStore.refresh()
		const data = await call('event_bookings.portal.settings.get_reviews', {
			company: companyStore.company || undefined,
			status: statusFilter.value || undefined,
		})
		rows.value = data.reviews || []
		const bl = await call('event_bookings.portal.settings.lookup', {
			doctype: 'Event Booking',
			limit: 50,
		})
		bookings.value = (bl || []).map((r) => r.value)
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || 'Could not load reviews'
	} finally {
		loading.value = false
	}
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
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || 'Update failed'
	} finally {
		busy.value = ''
	}
}

async function linkBooking(row) {
	const event_booking = linkDraft[row.name]
	if (!event_booking) return
	try {
		const result = await call('event_bookings.portal.settings.link_review_booking', {
			name: row.name,
			event_booking,
		})
		row.event_booking = result.event_booking
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || 'Link failed'
	}
}

onMounted(load)
</script>
