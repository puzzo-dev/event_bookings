<template>
	<form
		v-if="isNew"
		class="space-y-4 rounded-xl border border-outline-gray-2 bg-surface-elevation-1 p-4 text-ink-gray-8 md:p-6"
		@submit.prevent="createQuote"
	>
		<DocForm v-model="form" doctype="Quotation" />
		<Button variant="solid" type="submit" :loading="saving">Submit quotation</Button>
	</form>

	<RecordView
		v-else
		:crumbs="[
			{ label: 'Quotations', route: { name: 'Quotations' } },
			{ label: form.name || route.params.name },
		]"
		:title="form.party_name || form.name || route.params.name"
		:subtitle="form.name"
		:status="form.status"
		:error="loadError"
		:facts="quotationFacts"
	>
		<template #actions>
			<Button
				v-if="form.docstatus === 1 && !form.event_booking && session.canWriteBookings"
				variant="solid"
				label="Create booking"
				@click="router.push({ name: 'BookingNew', query: { quotation: form.name } })"
			/>
			<Button
				v-if="form.event_booking"
				label="Open booking"
				@click="router.push({ name: 'BookingDetail', params: { name: form.event_booking } })"
			/>
		</template>

		<div class="flex items-end justify-between gap-4 border-b border-outline-gray-1 pb-4">
			<div>
				<div class="text-sm text-ink-gray-5">Total</div>
				<div class="text-2xl font-medium text-ink-gray-9">
					{{ formatMoney(form.grand_total, form.currency) }}
				</div>
			</div>
			<div v-if="form.transaction_date" class="text-sm text-ink-gray-6">
				{{ form.transaction_date }}
			</div>
		</div>

		<table class="mt-2 w-full text-left text-sm text-ink-gray-8">
			<thead class="text-xs uppercase text-ink-gray-5">
				<tr>
					<th class="py-2 font-medium">Item</th>
					<th class="py-2 font-medium">Qty</th>
					<th class="py-2 font-medium">Rate</th>
					<th class="py-2 text-right font-medium">Amount</th>
				</tr>
			</thead>
			<tbody>
				<tr
					v-for="(row, idx) in form.items || []"
					:key="idx"
					class="border-t border-outline-gray-1"
				>
					<td class="py-3 text-ink-gray-9">{{ row.item_name || row.item_code }}</td>
					<td class="py-3">{{ row.qty }}</td>
					<td class="py-3">{{ row.rate }}</td>
					<td class="py-3 text-right">{{ formatMoney(row.amount, form.currency) }}</td>
				</tr>
				<tr v-if="!(form.items || []).length">
					<td colspan="4" class="py-6 text-ink-gray-5">No items on this quotation.</td>
				</tr>
			</tbody>
		</table>
	</RecordView>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, call } from 'frappe-ui'
import { notifyError, notifySuccess } from '@/utils/notify'
import DocForm from '@/components/DocForm.vue'
import RecordView from '@/components/RecordView.vue'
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
	items: [{ item_code: '', qty: 1, rate: 0 }],
})
const saving = ref(false)
const loadError = ref('')

const quotationFacts = computed(() =>
	[
		{ label: 'Party type', value: form.quotation_to },
		{ label: 'Company', value: form.company },
		{ label: 'Currency', value: form.currency },
		form.conversion_rate && form.conversion_rate !== 1
			? { label: 'Exchange rate', value: String(form.conversion_rate) }
			: null,
		form.event_booking
			? {
					label: 'Booking',
					value: form.event_booking,
					to: { name: 'BookingDetail', params: { name: form.event_booking } },
				}
			: null,
	].filter(Boolean),
)

const companyCurrency = computed(
	() =>
		companyStore.currencyForCompany(form.company) ||
		companyStore.currencyForCompany(companyStore.company) ||
		companyStore.currency ||
		'',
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

watch(
	() => form.currency,
	() => {
		onCurrencyChange()
	},
)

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
	try {
		const result = await call('event_bookings.portal.api.create_quotation', {
			quotation_to: form.quotation_to,
			party_name: form.party_name,
			items: form.items,
			company: form.company || companyStore.company || undefined,
			currency: form.currency || undefined,
			conversion_rate: form.conversion_rate,
			fields: { ...form },
			submit: 1,
		})
		notifySuccess('Quotation submitted')
		router.replace({ name: 'QuotationDetail', params: { name: result.quotation } })
	} catch (e) {
		notifyError(e, 'Quotation failed')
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
	await loadQuotation()
})
</script>
