<template>
	<div class="mx-auto max-w-3xl space-y-4">
		<div class="flex items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-gray-900">
					{{ isNew ? 'New Purchase' : form.name }}
				</h1>
				<p class="mt-1 text-sm text-gray-600">
					PO + Invoice always. Payment and Purchase Receipt when you choose.
				</p>
			</div>
			<router-link to="/purchases" class="text-sm text-gray-600 hover:underline">
				Back
			</router-link>
		</div>

		<div
			v-if="result"
			class="space-y-2 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-900"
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
			class="space-y-4 rounded-xl border border-gray-200 bg-white p-4 md:p-6"
			@submit.prevent="submit"
		>
			<div class="grid gap-4 sm:grid-cols-2">
				<FormControl
					v-model="form.company"
					label="Company"
					type="select"
					:options="companyOptions"
					required
					@change="onCompanyChange"
				/>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Supplier</span>
					<input
						v-model="form.supplier"
						required
						list="portal-suppliers"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
					<datalist id="portal-suppliers">
						<option v-for="s in suppliers" :key="s" :value="s" />
					</datalist>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Event Booking (optional)</span>
					<input
						v-model="form.event_booking"
						list="portal-bookings"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
					<datalist id="portal-bookings">
						<option v-for="b in bookings" :key="b" :value="b" />
					</datalist>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Currency</span>
					<input
						v-model="form.currency"
						list="portal-currencies"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
					<datalist id="portal-currencies">
						<option v-for="c in currencies" :key="c" :value="c" />
					</datalist>
				</label>
			</div>

			<div class="space-y-2">
				<h2 class="text-base font-semibold text-gray-900">Lines</h2>
				<div
					v-for="(line, idx) in form.items"
					:key="idx"
					class="grid gap-2 sm:grid-cols-12"
				>
					<input
						v-model="line.item_code"
						list="portal-items"
						required
						placeholder="Item"
						class="rounded-md border border-gray-300 px-3 py-2 text-sm sm:col-span-5"
					/>
					<input
						v-model.number="line.qty"
						type="number"
						min="0.01"
						step="any"
						required
						class="rounded-md border border-gray-300 px-3 py-2 text-sm sm:col-span-2"
					/>
					<input
						v-model.number="line.rate"
						type="number"
						min="0"
						step="any"
						class="rounded-md border border-gray-300 px-3 py-2 text-sm sm:col-span-3"
					/>
					<button
						type="button"
						class="rounded-md border border-gray-300 px-3 py-2 text-sm sm:col-span-2"
						@click="form.items.splice(idx, 1)"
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
					@click="form.items.push({ item_code: '', qty: 1, rate: 0 })"
				>
					Add line
				</Button>
			</div>

			<label class="flex items-center gap-2 text-sm text-gray-800">
				<input v-model="form.record_payment" type="checkbox" class="size-4" />
				Record payment now
			</label>

			<div
				v-if="form.record_payment"
				class="grid gap-4 rounded-lg border border-gray-100 bg-gray-50 p-4 sm:grid-cols-2"
			>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Amount paid</span>
					<input
						v-model.number="form.paid_amount"
						type="number"
						min="0.01"
						step="any"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Mode of Payment</span>
					<input
						v-model="form.mode_of_payment"
						list="portal-mop"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
					<datalist id="portal-mop">
						<option v-for="m in modes" :key="m" :value="m" />
					</datalist>
				</label>
				<label class="block text-sm sm:col-span-2">
					<span class="mb-1 block text-gray-700">Transaction / reference no.</span>
					<input
						v-model="form.reference_no"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
				</label>
			</div>

			<p class="text-xs text-gray-500">
				Purchase Receipt is not created here — add it later from the order.
			</p>

			<div
				v-if="error"
				class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
			>
				{{ error }}
			</div>

			<Button variant="solid" type="submit" :loading="saving">Post purchase</Button>
		</form>

		<div
			v-if="!isNew"
			class="space-y-4 rounded-xl border border-gray-200 bg-white p-4 md:p-6"
		>
			<div
				v-if="loadError"
				class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
			>
				{{ loadError }}
			</div>
			<template v-else-if="detail">
				<div class="grid gap-3 text-sm sm:grid-cols-2">
					<div>
						<span class="text-gray-500">Supplier</span>
						<p class="font-medium">{{ detail.supplier }}</p>
					</div>
					<div>
						<span class="text-gray-500">Status</span>
						<p class="font-medium">{{ detail.status }}</p>
					</div>
					<div>
						<span class="text-gray-500">Received / Billed</span>
						<p class="font-medium">
							{{ pct(detail.per_received) }} / {{ pct(detail.per_billed) }}
						</p>
					</div>
				</div>
				<div class="flex flex-wrap gap-2">
					<a
						:href="deskUrl('purchase-order', detail.name)"
						class="rounded-md border border-gray-300 px-3 py-2 text-sm hover:bg-gray-50"
					>
						Open in Desk
					</a>
					<Button
						v-if="session.canWriteBookings && Number(detail.per_received) < 100"
						variant="subtle"
						:loading="prLoading"
						@click="makePR"
					>
						Create Purchase Receipt
					</Button>
				</div>

				<section
					v-if="invoice && Number(invoice.outstanding_amount) > 0"
					class="space-y-3 border-t border-gray-100 pt-4"
				>
					<label class="flex items-center gap-2 text-sm">
						<input v-model="payLater" type="checkbox" class="size-4" />
						Record payment against invoice {{ invoice.name }}
					</label>
					<div v-if="payLater" class="grid gap-3 sm:grid-cols-2">
						<label class="block text-sm">
							<span class="mb-1 block text-gray-700">Amount</span>
							<input
								v-model.number="laterPay.paid_amount"
								type="number"
								min="0.01"
								step="any"
								class="w-full rounded-md border border-gray-300 px-3 py-2"
							/>
						</label>
						<label class="block text-sm">
							<span class="mb-1 block text-gray-700">Mode of Payment</span>
							<input
								v-model="laterPay.mode_of_payment"
								list="portal-mop"
								class="w-full rounded-md border border-gray-300 px-3 py-2"
							/>
						</label>
						<label class="block text-sm sm:col-span-2">
							<span class="mb-1 block text-gray-700">Reference no.</span>
							<input
								v-model="laterPay.reference_no"
								class="w-full rounded-md border border-gray-300 px-3 py-2"
							/>
						</label>
						<Button variant="solid" :loading="payLoading" @click="payNow">
							Submit payment
						</Button>
					</div>
				</section>
			</template>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { Button, FormControl, call } from 'frappe-ui'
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

function onCompanyChange() {
	form.currency = companyStore.currencyForCompany(form.company) || ''
}

const suppliers = ref([])
const bookings = ref([])
const items = ref([])
const currencies = ref([])
const modes = ref([])
const saving = ref(false)
const error = ref('')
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
	error.value = ''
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
	} catch (e) {
		error.value = e?.messages?.[0] || e?.message || 'Purchase failed'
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
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Payment failed'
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
		window.open(deskUrl('purchase-receipt', pr.purchase_receipt), '_blank')
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Receipt failed'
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
