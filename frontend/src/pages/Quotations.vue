<template>
	<div class="space-y-4">
		<div class="flex items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-gray-900">Quotations</h1>
				<p class="mt-1 text-sm text-gray-600">
					Quote a Lead or Customer, then create the booking.
				</p>
			</div>
			<router-link
				v-if="session.canWriteBookings"
				to="/quotations/new"
				class="rounded-md bg-gray-900 px-3 py-2 text-sm font-medium text-white hover:bg-gray-800"
			>
				New quotation
			</router-link>
		</div>

		<div
			v-if="quotations.loading"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			Loading…
		</div>
		<div
			v-else-if="!rows.length"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			No quotations yet. Start from a Lead or create a quotation for a Customer.
		</div>
		<div v-else class="overflow-hidden rounded-xl border border-gray-200 bg-white">
			<table class="min-w-full text-left text-sm">
				<thead class="bg-gray-50 text-xs uppercase text-gray-500">
					<tr>
						<th class="px-4 py-3 font-medium">Quotation</th>
						<th class="px-4 py-3 font-medium">Party</th>
						<th class="px-4 py-3 font-medium">Status</th>
						<th class="px-4 py-3 font-medium">Total</th>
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
								:to="`/quotations/${row.name}`"
								class="font-medium text-gray-900 hover:underline"
							>
								{{ row.name }}
							</router-link>
						</td>
						<td class="px-4 py-3 text-gray-700">
							{{ row.quotation_to }} · {{ row.party_name }}
						</td>
						<td class="px-4 py-3 text-gray-700">{{ row.status }}</td>
						<td class="px-4 py-3 text-gray-700">
							{{ formatMoney(row.grand_total, row.currency) }}
						</td>
						<td class="px-4 py-3 text-gray-700">{{ row.transaction_date || '—' }}</td>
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
import { useCompanyStore } from '../stores/company'

const session = sessionStore()
const companyStore = useCompanyStore()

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
