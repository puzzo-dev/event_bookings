<template>
	<div class="flex h-full flex-col gap-6 px-6 py-8 text-ink-gray-8">
		<div class="flex justify-between px-2">
			<div class="flex flex-col gap-1">
				<h2 class="h-5 text-2xl-semibold leading-none">Defaults</h2>
				<p class="text-p-base text-ink-gray-6">
					Tax profile and customer group used when the portal creates quotations and sales.
				</p>
			</div>
			<Button
				v-if="dirty"
				label="Update"
				variant="solid"
				:loading="saving"
				@click="save"
			/>
		</div>
		<div class="flex flex-1 flex-col overflow-y-auto">
			<div class="flex items-center justify-between gap-4 px-2 py-3">
				<div class="flex flex-col">
					<div class="truncate text-p-base-medium text-ink-gray-7">
						Default Customer Group
					</div>
					<div class="text-p-sm text-ink-gray-5">
						New customers from a lead or a sale are filed in this group.
					</div>
				</div>
				<FormControl
					v-model="form.default_customer_group"
					type="autocomplete"
					:options="customerGroups"
					class="w-56"
				/>
			</div>
			<div class="mx-2 h-px border-t border-outline-gray-2" />
			<div class="flex items-center justify-between gap-4 px-2 py-3">
				<div class="flex flex-col">
					<div class="truncate text-p-base-medium text-ink-gray-7">
						Sales Taxes and Charges
					</div>
					<div class="text-p-sm text-ink-gray-5">
						Quotations and sales use this template. Empty uses the company default.
					</div>
				</div>
				<FormControl
					v-model="form.default_sales_taxes_and_charges_template"
					type="autocomplete"
					:options="taxTemplates"
					class="w-56"
				/>
			</div>
		</div>
		<p v-if="message" class="px-2 text-p-sm text-ink-gray-6">{{ message }}</p>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, FormControl, call } from 'frappe-ui'

const form = reactive({
	default_customer_group: '',
	default_sales_taxes_and_charges_template: '',
})
const original = ref('')
const customerGroups = ref([])
const taxTemplates = ref([])
const saving = ref(false)
const message = ref('')

const dirty = computed(() => JSON.stringify(form) !== original.value)

function snapshot() {
	original.value = JSON.stringify(form)
}

async function load() {
	const data = await call('event_bookings.portal.settings.get_settings')
	form.default_customer_group = data.default_customer_group || ''
	form.default_sales_taxes_and_charges_template =
		data.default_sales_taxes_and_charges_template || ''
	snapshot()
	const [groups, taxes] = await Promise.all([
		call('event_bookings.portal.settings.lookup', { doctype: 'Customer Group', limit: 50 }),
		call('event_bookings.portal.settings.lookup', {
			doctype: 'Sales Taxes and Charges Template',
			limit: 50,
		}),
	])
	customerGroups.value = (groups || []).map((r) => ({ label: r.label, value: r.value }))
	taxTemplates.value = (taxes || []).map((r) => ({ label: r.label, value: r.value }))
}

async function save() {
	saving.value = true
	message.value = ''
	try {
		await call('event_bookings.portal.settings.save_settings', { doc: { ...form } })
		snapshot()
		message.value = 'Saved.'
	} catch (e) {
		message.value = e?.messages?.[0] || e?.message || 'Save failed'
	} finally {
		saving.value = false
	}
}

onMounted(load)
</script>
