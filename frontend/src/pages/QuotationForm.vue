<template>
	<div class="mx-auto max-w-3xl space-y-4">
		<div class="flex items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-gray-900">
					{{ isNew ? 'New Quotation' : form.name }}
				</h1>
				<p v-if="!isNew" class="mt-1 text-sm text-gray-600">
					{{ form.status }} · {{ form.quotation_to }} {{ form.party_name }}
				</p>
			</div>
			<router-link to="/quotations" class="text-sm text-gray-600 hover:underline">
				Back to list
			</router-link>
		</div>

		<div
			v-if="loadError"
			class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
		>
			{{ loadError }}
		</div>

		<form
			v-if="isNew"
			class="space-y-4 rounded-xl border border-gray-200 bg-white p-4 md:p-6"
			@submit.prevent="createQuote"
		>
			<div class="grid gap-4 sm:grid-cols-2">
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Quote to</span>
					<select
						v-model="form.quotation_to"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						@change="form.party_name = ''"
					>
						<option value="Lead">Lead</option>
						<option value="Customer">Customer</option>
					</select>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">{{ form.quotation_to }}</span>
					<input
						v-model="form.party_name"
						required
						:list="form.quotation_to === 'Lead' ? 'portal-leads' : 'portal-customers'"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:placeholder="form.quotation_to"
					/>
					<datalist id="portal-leads">
						<option v-for="l in leads" :key="l" :value="l" />
					</datalist>
					<datalist id="portal-customers">
						<option v-for="c in customers" :key="c" :value="c" />
					</datalist>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Currency</span>
					<input
						v-model="form.currency"
						list="portal-currencies"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						placeholder="Company default"
						@change="onCurrencyChange"
					/>
					<datalist id="portal-currencies">
						<option v-for="c in currencies" :key="c" :value="c" />
					</datalist>
					<span class="mt-1 block text-xs text-gray-500">
						Defaults to company currency; override per quote like Desk.
					</span>
				</label>
				<label v-if="needsExchangeRate" class="block text-sm">
					<span class="mb-1 block text-gray-700">Exchange Rate (→ {{ companyCurrency }})</span>
					<input
						v-model.number="form.conversion_rate"
						type="number"
						min="0"
						step="any"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
				</label>
			</div>

			<div class="space-y-2">
				<h2 class="text-base font-semibold text-gray-900">Lines</h2>
				<div
					v-for="(line, idx) in quoteLines"
					:key="idx"
					class="grid gap-2 sm:grid-cols-12"
				>
					<input
						v-model="line.item_code"
						list="portal-items"
						placeholder="Item"
						required
						class="rounded-md border border-gray-300 px-3 py-2 text-sm sm:col-span-5"
					/>
					<input
						v-model.number="line.qty"
						type="number"
						min="0.01"
						step="any"
						placeholder="Qty"
						required
						class="rounded-md border border-gray-300 px-3 py-2 text-sm sm:col-span-2"
					/>
					<input
						v-model.number="line.rate"
						type="number"
						min="0"
						step="any"
						placeholder="Rate"
						class="rounded-md border border-gray-300 px-3 py-2 text-sm sm:col-span-3"
					/>
					<button
						type="button"
						class="rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-600 hover:bg-gray-50 sm:col-span-2"
						@click="quoteLines.splice(idx, 1)"
					>
						Remove
					</button>
				</div>
				<datalist id="portal-items">
					<option v-for="i in items" :key="i" :value="i" />
				</datalist>
				<Button
					variant="subtle"
					type="button"
					@click="quoteLines.push({ item_code: '', qty: 1, rate: 0 })"
				>
					Add line
				</Button>
			</div>

			<div
				v-if="saveError"
				class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
			>
				{{ saveError }}
			</div>

			<Button variant="solid" type="submit" :loading="saving">
				Submit quotation
			</Button>
		</form>

		<div
			v-else
			class="space-y-4 rounded-xl border border-gray-200 bg-white p-4 md:p-6"
		>
			<div class="grid gap-3 text-sm sm:grid-cols-2">
				<div>
					<span class="text-gray-500">Party</span>
					<p class="font-medium text-gray-900">
						{{ form.quotation_to }} · {{ form.party_name }}
					</p>
				</div>
				<div>
					<span class="text-gray-500">Total</span>
					<p class="font-medium text-gray-900">
						{{ formatMoney(form.grand_total, form.currency) }}
					</p>
				</div>
				<div>
					<span class="text-gray-500">Currency</span>
					<p class="font-medium text-gray-900">{{ form.currency || '—' }}</p>
				</div>
				<div v-if="form.conversion_rate && form.conversion_rate !== 1">
					<span class="text-gray-500">Exchange Rate</span>
					<p class="font-medium text-gray-900">{{ form.conversion_rate }}</p>
				</div>
			</div>

			<table class="min-w-full text-left text-sm">
				<thead class="bg-gray-50 text-xs uppercase text-gray-500">
					<tr>
						<th class="px-3 py-2 font-medium">Item</th>
						<th class="px-3 py-2 font-medium">Qty</th>
						<th class="px-3 py-2 font-medium">Rate</th>
						<th class="px-3 py-2 font-medium">Amount</th>
					</tr>
				</thead>
				<tbody>
					<tr
						v-for="(row, idx) in form.items || []"
						:key="idx"
						class="border-t border-gray-100"
					>
						<td class="px-3 py-2">{{ row.item_code }}</td>
						<td class="px-3 py-2">{{ row.qty }}</td>
						<td class="px-3 py-2">{{ row.rate }}</td>
						<td class="px-3 py-2">{{ row.amount }}</td>
					</tr>
				</tbody>
			</table>

			<div class="flex flex-wrap gap-2">
				<router-link
					v-if="form.docstatus === 1 && !form.event_booking && session.canWriteBookings"
					:to="{ name: 'BookingNew', query: { quotation: form.name } }"
					class="inline-flex items-center rounded-md bg-gray-900 px-3 py-2 text-sm font-medium text-white hover:bg-gray-800"
				>
					Create booking
				</router-link>
				<router-link
					v-if="form.event_booking"
					:to="`/bookings/${form.event_booking}`"
					class="inline-flex items-center rounded-md border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
				>
					Booking {{ form.event_booking }}
				</router-link>
			</div>
		</div>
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

const isNew = computed(() => route.name === 'QuotationNew')
const form = reactive({
	name: '',
	quotation_to: 'Lead',
	party_name: '',
	status: '',
	docstatus: 0,
	grand_total: 0,
	currency: '',
	conversion_rate: 1,
	event_booking: '',
	items: [],
})

const leads = ref([])
const customers = ref([])
const items = ref([])
const currencies = ref([])
const quoteLines = ref([{ item_code: '', qty: 1, rate: 0 }])
const saving = ref(false)
const saveError = ref('')
const loadError = ref('')

const companyCurrency = computed(
	() => companyStore.currencyForCompany(companyStore.company) || companyStore.currency || '',
)
const needsExchangeRate = computed(() => {
	const cur = (form.currency || companyCurrency.value || '').trim()
	return !!(cur && companyCurrency.value && cur !== companyCurrency.value)
})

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

async function loadOptions() {
	const [leadList, custList, itemList, currencyList] = await Promise.all([
		call('frappe.client.get_list', {
			doctype: 'Lead',
			fields: ['name'],
			limit_page_length: 50,
			order_by: 'modified desc',
		}),
		call('frappe.client.get_list', {
			doctype: 'Customer',
			fields: ['name'],
			limit_page_length: 50,
			order_by: 'modified desc',
		}),
		call('frappe.client.get_list', {
			doctype: 'Item',
			fields: ['name'],
			filters: { disabled: 0, is_sales_item: 1 },
			limit_page_length: 50,
			order_by: 'name asc',
		}),
		call('frappe.client.get_list', {
			doctype: 'Currency',
			fields: ['name'],
			filters: { enabled: 1 },
			limit_page_length: 200,
			order_by: 'name asc',
		}),
	])
	leads.value = (leadList || []).map((r) => r.name)
	customers.value = (custList || []).map((r) => r.name)
	items.value = (itemList || []).map((r) => r.name)
	currencies.value = (currencyList || []).map((r) => r.name)
}

async function onCurrencyChange() {
	if (!needsExchangeRate.value) {
		form.conversion_rate = 1
		return
	}
	try {
		const result = await call('event_bookings.portal.api.get_exchange_rate', {
			from_currency: form.currency,
			to_currency: companyCurrency.value,
			args: 'for_selling',
		})
		form.conversion_rate = result?.exchange_rate || 0
	} catch {
		form.conversion_rate = 0
	}
}

async function loadQuotation() {
	if (isNew.value) return
	loadError.value = ''
	try {
		const data = await call('event_bookings.portal.api.get_quotation', {
			name: route.params.name,
		})
		Object.assign(form, data)
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Could not load quotation'
	}
}

async function createQuote() {
	saving.value = true
	saveError.value = ''
	try {
		const result = await call('event_bookings.portal.api.create_quotation', {
			quotation_to: form.quotation_to,
			party_name: form.party_name,
			items: quoteLines.value,
			company: companyStore.company || undefined,
			currency: form.currency || undefined,
			conversion_rate: needsExchangeRate.value ? form.conversion_rate : undefined,
			submit: 1,
		})
		router.replace({ name: 'QuotationDetail', params: { name: result.quotation } })
	} catch (e) {
		saveError.value = e?.messages?.[0] || e?.message || 'Quotation failed'
	} finally {
		saving.value = false
	}
}

onMounted(async () => {
	if (!companyStore.companies.length) {
		await companyStore.refresh()
	}
	if (route.query.quotation_to) {
		form.quotation_to = route.query.quotation_to
	}
	if (route.query.party_name) {
		form.party_name = route.query.party_name
	}
	if (isNew.value && !form.currency) {
		form.currency = companyCurrency.value || ''
		form.conversion_rate = 1
	}
	await loadOptions()
	await loadQuotation()
})
</script>
