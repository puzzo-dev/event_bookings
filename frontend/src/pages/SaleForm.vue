<template>
	<div v-if="isNew" class="space-y-4">
		<div
			v-if="result"
			class="space-y-2 rounded-xl border border-outline-green-1 bg-surface-green-1 p-4 text-sm text-ink-green-3"
		>
			<p class="font-medium">Sale posted</p>
			<ul class="list-inside list-disc">
				<li>
					<a :href="deskUrl('sales-order', result.sales_order)" class="underline">
						Sales Order {{ result.sales_order }}
					</a>
					— {{ result.sales_order_status }}
				</li>
				<li>
					<a :href="deskUrl('sales-invoice', result.sales_invoice)" class="underline">
						Sales Invoice {{ result.sales_invoice }}
					</a>
				</li>
				<li v-if="result.payment_entry">
					<a :href="deskUrl('payment-entry', result.payment_entry)" class="underline">
						Payment {{ result.payment_entry }}
					</a>
				</li>
				<li v-else>No payment recorded (can add later).</li>
			</ul>
			<p>
				Outstanding:
				{{ formatMoney(result.outstanding_amount, result.currency) }}
			</p>
		</div>

		<form
			v-if="isNew && !result"
			class="space-y-4 rounded-xl border border-outline-gray-2 bg-surface-elevation-1 p-4 text-ink-gray-8 md:p-6"
			@submit.prevent="submit"
		>
			<DocForm v-model="form" doctype="Sales Order" />

			<Checkbox v-model="form.record_payment" label="Record payment now" />

			<div
				v-if="form.record_payment"
				class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4"
			>
				<DocForm v-model="form" doctype="Payment Entry" :show-tables="false" />
			</div>

			<p class="text-xs text-ink-gray-5">
				Delivery Note is not created here — add it later from the order.
			</p>

			<Button variant="solid" type="submit" :loading="saving">Post sale</Button>
		</form>
	</div>

	<RecordView
		v-else
		:crumbs="[
			{ label: 'Sales', route: { name: 'Sales' } },
			{ label: detail?.name || route.params.name },
		]"
		:title="detail?.customer || route.params.name"
		:subtitle="detail?.name"
		:status="detail?.status"
		:error="loadError"
		:facts="saleFacts"
	>
		<template #actions>
			<Button
				v-if="detail && session.canWriteBookings && Number(detail.per_delivered) < 100"
				label="Create Delivery Note"
				:loading="dnLoading"
				@click="makeDN"
			/>
			<Button v-if="detail" label="Open in Desk" @click="openDesk('sales-order', detail.name)" />
		</template>

		<div v-if="detail" class="flex flex-col gap-8">
			<div class="flex items-end justify-between border-b border-outline-gray-1 pb-4">
				<div>
					<div class="text-sm text-ink-gray-5">Total</div>
					<div class="text-2xl font-medium text-ink-gray-9">
						{{ formatMoney(detail.grand_total, detail.currency) }}
					</div>
				</div>
				<div class="text-sm text-ink-gray-6">{{ detail.transaction_date }}</div>
			</div>

			<table class="w-full text-left text-sm text-ink-gray-8">
				<thead class="text-xs uppercase text-ink-gray-5">
					<tr>
						<th class="py-2 font-medium">Item</th>
						<th class="py-2 font-medium">Qty</th>
						<th class="py-2 text-right font-medium">Amount</th>
					</tr>
				</thead>
				<tbody>
					<tr
						v-for="(row, idx) in detail.items || []"
						:key="idx"
						class="border-t border-outline-gray-1"
					>
						<td class="py-3 text-ink-gray-9">{{ row.item_name || row.item_code }}</td>
						<td class="py-3">{{ row.qty }}</td>
						<td class="py-3 text-right">{{ formatMoney(row.amount, detail.currency) }}</td>
					</tr>
				</tbody>
			</table>

			<section v-if="invoice && Number(invoice.outstanding_amount) > 0" class="max-w-xl">
				<h3 class="text-base font-medium text-ink-gray-9">Record a payment</h3>
				<p class="mt-1 text-sm text-ink-gray-6">
					{{ formatMoney(invoice.outstanding_amount, invoice.currency) }} still open on
					{{ invoice.name }}.
				</p>
				<div class="mt-4 space-y-3">
					<Checkbox v-model="payLater" label="Record payment now" />
					<div v-if="payLater" class="space-y-3">
						<DocForm v-model="laterPay" doctype="Payment Entry" :show-tables="false" />
						<Button variant="solid" :loading="payLoading" @click="payNow">Submit payment</Button>
					</div>
				</div>
			</section>
		</div>
	</RecordView>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Button, Checkbox, call } from 'frappe-ui'
import { notifyError, notifySuccess } from '@/utils/notify'
import DocForm from '@/components/DocForm.vue'
import RecordView from '@/components/RecordView.vue'
import { sessionStore } from '../stores/session'
import { useCompanyStore } from '../stores/company'
import { deskUrl } from '../utils/desk'

const route = useRoute()
const session = sessionStore()
const companyStore = useCompanyStore()

const isNew = computed(() => route.name === 'SaleNew')
const form = reactive({
	company: '',
	event_booking: '',
	customer: '',
	currency: '',
	conversion_rate: 1,
	items: [{ item_code: '', qty: 1, rate: 0 }],
	record_payment: false,
	paid_amount: null,
	mode_of_payment: '',
	reference_no: '',
})

const bookings = ref([])
const customers = ref([])
const items = ref([])
const currencies = ref([])
const modes = ref([])
const saving = ref(false)
const result = ref(null)
const detail = ref(null)
const invoice = ref(null)
const loadError = ref('')
const payLater = ref(false)
const laterPay = reactive({
	paid_amount: null,
	mode_of_payment: '',
	reference_no: '',
})
const payLoading = ref(false)
const dnLoading = ref(false)

const companyOptions = computed(() =>
	(companyStore.companies || []).map((c) => ({
		label: `${c.name} (${c.default_currency})`,
		value: c.name,
	})),
)
const bookingOptions = computed(() =>
	bookings.value.map((b) => ({
		label: b.event_name ? `${b.name} · ${b.event_name}` : b.name,
		value: b.name,
	})),
)
const customerOptions = computed(() => customers.value.map((c) => ({ label: c, value: c })))
const itemOptions = computed(() => items.value.map((i) => ({ label: i, value: i })))
const currencyOptions = computed(() => currencies.value.map((c) => ({ label: c, value: c })))
const modeOptions = computed(() => modes.value.map((m) => ({ label: m, value: m })))
const companyCurrency = computed(
	() => companyStore.currencyForCompany(form.company) || '',
)

function onCompanyChange() {
	form.currency = companyCurrency.value || ''
	form.conversion_rate = 1
}
const needsFx = computed(
	() => form.currency && companyCurrency.value && form.currency !== companyCurrency.value,
)

function openDesk(doctype, name) {
	window.open(deskUrl(doctype, name), '_blank')
}

function pct(v) {
	return `${Number(v || 0).toFixed(0)}%`
}

const saleFacts = computed(() => {
	const row = detail.value
	if (!row) return []
	return [
		{ label: 'Company', value: row.company },
		{ label: 'Delivered', value: pct(row.per_delivered) },
		{ label: 'Billed', value: pct(row.per_billed) },
		row.event_booking
			? {
					label: 'Booking',
					value: row.event_booking,
					to: { name: 'BookingDetail', params: { name: row.event_booking } },
				}
			: null,
		invoice.value
			? { label: 'Invoice', value: invoice.value.name, href: deskUrl('sales-invoice', invoice.value.name) }
			: null,
	].filter(Boolean)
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
	const [b, c, i, cur, mop] = await Promise.all([
		call('frappe.client.get_list', {
			doctype: 'Event Booking',
			fields: ['name', 'event_name', 'customer', 'quotation', 'company'],
			filters: { docstatus: ['<', 2], status: ['!=', 'Cancelled'] },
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
		}),
		call('frappe.client.get_list', {
			doctype: 'Mode of Payment',
			fields: ['name'],
			limit_page_length: 50,
		}),
	])
	bookings.value = b || []
	customers.value = (c || []).map((r) => r.name)
	items.value = (i || []).map((r) => r.name)
	currencies.value = (cur || []).map((r) => r.name)
	modes.value = (mop || []).map((r) => r.name)
}

watch(
	() => form.event_booking,
	() => onBookingChange(),
)
watch(
	() => form.company,
	() => onCompanyChange(),
)

function onBookingChange() {
	const row = bookings.value.find((x) => x.name === form.event_booking)
	if (row?.customer) form.customer = row.customer
	if (row?.company) {
		form.company = row.company
		onCompanyChange()
	}
}

async function submit() {
	saving.value = true
	try {
		const payload = {
			...form,
			company: form.company,
			client_token: crypto.randomUUID?.() || `${Date.now()}`,
			record_payment: form.record_payment ? 1 : 0,
		}
		if (!form.record_payment) {
			delete payload.paid_amount
			delete payload.mode_of_payment
			delete payload.reference_no
		}
		result.value = await call('event_bookings.portal.commerce.post_sale', {
			doc: payload,
		})
		notifySuccess('Sale posted')
	} catch (e) {
		notifyError(e, 'Sale failed')
	} finally {
		saving.value = false
	}
}

async function loadDetail() {
	if (isNew.value) return
	loadError.value = ''
	try {
		detail.value = await call('frappe.client.get', {
			doctype: 'Sales Order',
			name: route.params.name,
		})
		form.name = detail.value.name
		const inv = await call('frappe.client.get_list', {
			doctype: 'Sales Invoice Item',
			fields: ['parent'],
			filters: { sales_order: route.params.name, docstatus: 1 },
			limit_page_length: 1,
		})
		if (inv?.[0]?.parent) {
			invoice.value = await call('frappe.client.get', {
				doctype: 'Sales Invoice',
				name: inv[0].parent,
			})
			laterPay.paid_amount = invoice.value.outstanding_amount
		}
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Could not load order'
	}
}

async function payNow() {
	if (!invoice.value) return
	payLoading.value = true
	try {
		await call('event_bookings.portal.commerce.record_sale_payment', {
			sales_invoice: invoice.value.name,
			...laterPay,
		})
		await loadDetail()
		payLater.value = false
		notifySuccess('Payment recorded')
	} catch (e) {
		notifyError(e, 'Payment failed')
	} finally {
		payLoading.value = false
	}
}

async function makeDN() {
	dnLoading.value = true
	try {
		const dn = await call('event_bookings.portal.commerce.create_delivery_note', {
			sales_order: route.params.name,
			submit: 1,
		})
		await loadDetail()
		notifySuccess('Delivery Note created')
		window.open(deskUrl('delivery-note', dn.delivery_note), '_blank')
	} catch (e) {
		notifyError(e, 'Delivery Note failed')
	} finally {
		dnLoading.value = false
	}
}

onMounted(async () => {
	if (!companyStore.companies.length) await companyStore.refresh()
	if (isNew.value && !form.company && companyOptions.value.length) {
		form.company = companyOptions.value[0].value
		onCompanyChange()
	}
	await loadOptions()
	await loadDetail()
})
</script>
