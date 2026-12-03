<template>
	<div class="space-y-6">
		<div class="flex flex-wrap items-end justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-ink-gray-9">Sales</h1>
				<p class="mt-1 text-sm text-ink-gray-6">
					Sales Order → Invoice; payment and Delivery Note optional / later.
				</p>
			</div>
			<div class="flex flex-wrap items-center gap-2">
				<FormControl
					v-model="company"
					type="select"
					:options="companyOptions"
					class="w-64"
					@change="load"
				/>
				<router-link
				v-if="session.canWriteBookings"
				to="/sales/new"
				class="rounded-md bg-gray-900 px-3 py-2 text-sm font-medium text-white hover:bg-gray-800"
			>
				New sale
			</router-link>
			</div>
		</div>

		<div
			v-if="error"
			class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
		>
			{{ error }}
		</div>

		<div
			v-if="loading && !cards.length"
			class="text-sm text-ink-gray-5"
		>
			Loading…
		</div>

		<div
			v-if="cards.length"
			class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5"
		>
			<NumberChart
				v-for="card in numberCards"
				:key="card.title"
				class="min-h-[100px] rounded-md border border-outline-gray-1"
				:config="card"
			/>
		</div>

		<div
			v-if="!loading && !orders.length"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			No sales orders yet for this company.
		</div>
		<div
			v-else-if="orders.length"
			class="overflow-hidden rounded-xl border border-gray-200 bg-white"
		>
			<table class="min-w-full text-left text-sm">
				<thead class="bg-gray-50 text-xs uppercase text-gray-500">
					<tr>
						<th class="px-4 py-3 font-medium">Order</th>
						<th class="px-4 py-3 font-medium">Customer</th>
						<th class="px-4 py-3 font-medium">Status</th>
						<th class="px-4 py-3 font-medium">Total</th>
						<th class="px-4 py-3 font-medium">Billed</th>
						<th class="px-4 py-3 font-medium">Delivered</th>
					</tr>
				</thead>
				<tbody>
					<tr
						v-for="row in orders"
						:key="row.name"
						class="border-t border-gray-100 hover:bg-gray-50"
					>
						<td class="px-4 py-3">
							<router-link
								:to="`/sales/${row.name}`"
								class="font-medium text-gray-900 hover:underline"
							>
								{{ row.name }}
							</router-link>
						</td>
						<td class="px-4 py-3 text-gray-700">{{ row.customer || '—' }}</td>
						<td class="px-4 py-3 text-gray-700">{{ row.status }}</td>
						<td class="px-4 py-3 text-gray-700">
							{{ formatMoney(row.grand_total, row.currency) }}
						</td>
						<td class="px-4 py-3 text-gray-700">{{ pct(row.per_billed) }}</td>
						<td class="px-4 py-3 text-gray-700">{{ pct(row.per_delivered) }}</td>
					</tr>
				</tbody>
			</table>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { FormControl, NumberChart, call } from 'frappe-ui'
import { sessionStore } from '../stores/session'
import { useCompanyStore } from '../stores/company'

const session = sessionStore()
const companyStore = useCompanyStore()
const loading = ref(false)
const error = ref('')
const cards = ref([])
const orders = ref([])
const company = ref('')
const companyOptions = computed(() =>
	(companyStore.companies || []).map((c) => ({
		label: `${c.name} (${c.default_currency})`,
		value: c.name,
	})),
)

const numberCards = computed(() =>
	cards.value.map((c) => ({
		title: c.title,
		value: c.value,
		prefix: '',
	})),
)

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

async function load() {
	loading.value = true
	error.value = ''
	try {
		if (!companyStore.companies.length) await companyStore.refresh()
		if (!company.value && companyOptions.value.length) {
			company.value = companyOptions.value[0].value
		}
		const data = await call('event_bookings.portal.commerce.get_sales_overview', {
			company: company.value || undefined,
		})
		cards.value = data.cards || []
		orders.value = data.orders || []
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || 'Could not load sales'
	} finally {
		loading.value = false
	}
}

onMounted(load)
</script>
