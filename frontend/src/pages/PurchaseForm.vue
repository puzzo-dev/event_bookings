<template>
	<div v-if="isNew" class="space-y-4">
		<div
			v-if="result"
			class="space-y-2 rounded-xl border border-outline-green-1 bg-surface-green-1 p-4 text-sm text-ink-green-3"
		>
			<p class="font-medium">Purchase posted</p>
			<ul class="list-inside list-disc">
				<li>
					<a :href="deskUrl('purchase-order', result.purchase_order)" class="underline">
						PO {{ result.purchase_order }}
					</a>
					— {{ result.purchase_order_status }}
				</li>
				<li>
					<a
						:href="deskUrl('purchase-invoice', result.purchase_invoice)"
						class="underline"
					>
						PI {{ result.purchase_invoice }}
					</a>
				</li>
				<li v-if="result.payment_entry">
					<a :href="deskUrl('payment-entry', result.payment_entry)" class="underline">
						Payment {{ result.payment_entry }}
					</a>
				</li>
				<li v-else>No payment recorded (can add later).</li>
			</ul>
		</div>

		<form
			v-if="isNew && !result"
			class="space-y-4 rounded-xl border border-outline-gray-2 bg-surface-elevation-1 p-4 text-ink-gray-8 md:p-6"
			@submit.prevent="submit"
		>
			<DocForm v-model="form" doctype="Purchase Order" />

			<Checkbox v-model="form.record_payment" label="Record payment now" />

			<div
				v-if="form.record_payment"
				class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4"
			>
				<DocForm v-model="form" doctype="Payment Entry" :show-tables="false" />
			</div>

			<p class="text-xs text-ink-gray-5">
				Purchase Receipt is not created here — add it later from the order.
			</p>

			<Button variant="solid" type="submit" :loading="saving">Post purchase</Button>
		</form>
	</div>

	<RecordView
		v-else
		:crumbs="[
			{ label: 'Purchases', route: { name: 'Purchases' } },
			{ label: detail?.name || route.params.name },
		]"
		:title="detail?.supplier || route.params.name"
		:subtitle="detail?.name"
		:status="detail?.status"
		:error="loadError"
		:facts="purchaseFacts"
	>
		<template #actions>
			<Button
				v-if="detail && session.canWriteBookings && Number(detail.per_received) < 100"
				label="Create Purchase Receipt"
				:loading="prLoading"
				@click="makePR"
			/>
			<Button v-if="detail" label="Open in Desk" @click="openDesk" />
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
const isNew = computed(() => route.name === 'PurchaseNew')

const form = reactive({
	company: '',
	supplier: '',
	event_booking: '',
	currency: '',
	items: [{ item_code: '', qty: 1, rate: 0 }],
	record_payment: false,
	paid_amount: null,
	mode_of_payment: '',
	reference_no: '',
	name: '',
})

const companyOptions = computed(() =>
	(companyStore.companies || []).map((c) => ({
		label: `${c.name} (${c.default_currency})`,
		value: c.name,
	})),
)

const supplierOptions = computed(() => suppliers.value.map((s) => ({ label: s, value: s })))
const bookingOptions = computed(() => bookings.value.map((b) => ({ label: b, value: b })))
const itemOptions = computed(() => items.value.map((i) => ({ label: i, value: i })))
const currencyOptions = computed(() => currencies.value.map((c) => ({ label: c, value: c })))
const modeOptions = computed(() => modes.value.map((m) => ({ label: m, value: m })))

watch(
	() => form.company,
	() => onCompanyChange(),
)

function onCompanyChange() {
	form.currency = companyStore.currencyForCompany(form.company) || ''
}

const suppliers = ref([])
const bookings = ref([])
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
const prLoading = ref(false)

function pct(v) {
	return `${Number(v || 0).toFixed(0)}%`
}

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

function openDesk() {
	if (detail.value) window.open(deskUrl('purchase-order', detail.value.name), '_blank')
}

const purchaseFacts = computed(() => {
	const row = detail.value
	if (!row) return []
	return [
		{ label: 'Company', value: row.company },
		{ label: 'Received', value: pct(row.per_received) },
		{ label: 'Billed', value: pct(row.per_billed) },
		row.event_booking
			? {
					label: 'Booking',
					value: row.event_booking,
					to: { name: 'BookingDetail', params: { name: row.event_booking } },
				}
			: null,
		invoice.value
			? {
					label: 'Invoice',
					value: invoice.value.name,
					href: deskUrl('purchase-invoice', invoice.value.name),
				}
			: null,
	].filter(Boolean)
})

async function loadOptions() {
	const [s, b, i, cur, mop] = await Promise.all([
		call('frappe.client.get_list', {
			doctype: 'Supplier',
			fields: ['name'],
			limit_page_length: 50,
			order_by: 'modified desc',
		}),
		call('frappe.client.get_list', {
			doctype: 'Event Booking',
			fields: ['name'],
			filters: { docstatus: ['<', 2], status: ['!=', 'Cancelled'] },
			limit_page_length: 50,
		}),
		call('frappe.client.get_list', {
			doctype: 'Item',
			fields: ['name'],
			filters: { disabled: 0, is_purchase_item: 1 },
			limit_page_length: 50,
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
	suppliers.value = (s || []).map((r) => r.name)
	bookings.value = (b || []).map((r) => r.name)
	items.value = (i || []).map((r) => r.name)
	currencies.value = (cur || []).map((r) => r.name)
	modes.value = (mop || []).map((r) => r.name)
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
		result.value = await call('event_bookings.portal.commerce.post_purchase', {
			doc: payload,
		})
		notifySuccess('Purchase posted')
	} catch (e) {
		notifyError(e, 'Purchase failed')
	} finally {
		saving.value = false
	}
}

async function loadDetail() {
	if (isNew.value) return
	try {
		detail.value = await call('frappe.client.get', {
			doctype: 'Purchase Order',
			name: route.params.name,
		})
		form.name = detail.value.name
		const inv = await call('frappe.client.get_list', {
			doctype: 'Purchase Invoice Item',
			fields: ['parent'],
			filters: { purchase_order: route.params.name, docstatus: 1 },
			limit_page_length: 1,
		})
		if (inv?.[0]?.parent) {
			invoice.value = await call('frappe.client.get', {
				doctype: 'Purchase Invoice',
				name: inv[0].parent,
			})
			laterPay.paid_amount = invoice.value.outstanding_amount
		}
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Could not load order'
	}
}

async function payNow() {
	payLoading.value = true
	try {
		await call('event_bookings.portal.commerce.record_purchase_payment', {
			purchase_invoice: invoice.value.name,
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

async function makePR() {
	prLoading.value = true
	try {
		const pr = await call('event_bookings.portal.commerce.create_purchase_receipt', {
			purchase_order: route.params.name,
			submit: 1,
		})
		await loadDetail()
		notifySuccess('Purchase Receipt created')
		window.open(deskUrl('purchase-receipt', pr.purchase_receipt), '_blank')
	} catch (e) {
		notifyError(e, 'Receipt failed')
	} finally {
		prLoading.value = false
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
