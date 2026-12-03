<template>
	<div class="space-y-4">
		<div class="flex items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-gray-900">Bookings</h1>
				<p class="mt-1 text-sm text-gray-600">
					Created from submitted quotations (Lead → Quotation → Booking).
				</p>
			</div>
			<router-link
				v-if="session.canWriteBookings"
				to="/quotations"
				class="rounded-md bg-gray-900 px-3 py-2 text-sm font-medium text-white hover:bg-gray-800"
			>
				From quotation
			</router-link>
		</div>

		<div
			v-if="bookings.loading"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			Loading…
		</div>
		<div
			v-else-if="!rows.length"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			No bookings yet. Submit a quotation, then create a booking from it.
		</div>
		<div v-else class="overflow-hidden rounded-xl border border-gray-200 bg-white">
			<table class="min-w-full text-left text-sm">
				<thead class="bg-gray-50 text-xs uppercase text-gray-500">
					<tr>
						<th class="px-4 py-3 font-medium">Event</th>
						<th class="px-4 py-3 font-medium">Customer</th>
						<th class="px-4 py-3 font-medium">Status</th>
						<th class="px-4 py-3 font-medium">Quotation</th>
						<th class="px-4 py-3 font-medium">Date</th>
					</tr>
				</thead>
				<tbody>
					<tr
						v-for="row in rows"
						:key="row.name"
						class="border-t border-gray-100 hover:bg-gray-50"
					>
						<td class="px-4 py-3">
							<router-link
								:to="`/bookings/${row.name}`"
								class="font-medium text-gray-900 hover:underline"
							>
								{{ row.event_name || row.name }}
							</router-link>
						</td>
						<td class="px-4 py-3 text-gray-700">{{ row.customer || '—' }}</td>
						<td class="px-4 py-3 text-gray-700">{{ row.status }}</td>
						<td class="px-4 py-3 text-gray-700">
							<router-link
								v-if="row.quotation"
								:to="`/quotations/${row.quotation}`"
								class="hover:underline"
							>
								{{ row.quotation }}
							</router-link>
							<span v-else>—</span>
						</td>
						<td class="px-4 py-3 text-gray-700">{{ row.event_date || '—' }}</td>
					</tr>
				</tbody>
			</table>
		</div>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { createListResource } from 'frappe-ui'
import { sessionStore } from '../stores/session'

const session = sessionStore()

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
</script>
