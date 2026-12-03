<template>
	<div class="space-y-4">
		<div class="flex items-center justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-gray-900">Leads</h1>
				<p class="mt-1 text-sm text-gray-600">
					Lead → Quotation → Booking → Sales
				</p>
			</div>
			<Button
				v-if="session.canWriteBookings"
				variant="solid"
				@click="showForm = !showForm"
			>
				{{ showForm ? 'Cancel' : 'New lead' }}
			</Button>
		</div>

		<form
			v-if="showForm"
			class="space-y-3 rounded-xl border border-gray-200 bg-white p-4 md:p-6"
			@submit.prevent="createLead"
		>
			<div class="grid gap-3 sm:grid-cols-3">
				<label class="block text-sm sm:col-span-1">
					<span class="mb-1 block text-gray-700">Lead name</span>
					<input
						v-model="form.lead_name"
						required
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Email</span>
					<input
						v-model="form.email_id"
						type="email"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Mobile</span>
					<input
						v-model="form.mobile_no"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
					/>
				</label>
			</div>
			<div
				v-if="formError"
				class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
			>
				{{ formError }}
			</div>
			<Button variant="solid" type="submit" :loading="saving">Create lead</Button>
		</form>

		<div
			v-if="leads.loading"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			Loading…
		</div>
		<div
			v-else-if="!rows.length"
			class="rounded-xl border border-gray-200 bg-white p-6 text-sm text-gray-500"
		>
			No leads yet. Create a lead, then quote them.
		</div>
		<div v-else class="overflow-hidden rounded-xl border border-gray-200 bg-white">
			<table class="min-w-full text-left text-sm">
				<thead class="bg-gray-50 text-xs uppercase text-gray-500">
					<tr>
						<th class="px-4 py-3 font-medium">Lead</th>
						<th class="px-4 py-3 font-medium">Status</th>
						<th class="px-4 py-3 font-medium">Email</th>
						<th class="px-4 py-3 font-medium">Mobile</th>
						<th class="px-4 py-3 font-medium"></th>
					</tr>
				</thead>
				<tbody>
					<tr
						v-for="row in rows"
						:key="row.name"
						class="border-t border-gray-100 hover:bg-gray-50"
					>
						<td class="px-4 py-3 font-medium text-gray-900">
							{{ row.lead_name || row.name }}
						</td>
						<td class="px-4 py-3 text-gray-700">{{ row.status || '—' }}</td>
						<td class="px-4 py-3 text-gray-700">{{ row.email_id || '—' }}</td>
						<td class="px-4 py-3 text-gray-700">{{ row.mobile_no || '—' }}</td>
						<td class="px-4 py-3 text-right">
							<router-link
								:to="{
									name: 'QuotationNew',
									query: { quotation_to: 'Lead', party_name: row.name },
								}"
								class="text-sm font-medium text-gray-900 hover:underline"
							>
								Quote
							</router-link>
						</td>
					</tr>
				</tbody>
			</table>
		</div>
	</div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { Button, call, createListResource } from 'frappe-ui'
import { sessionStore } from '../stores/session'

const session = sessionStore()
const showForm = ref(false)
const saving = ref(false)
const formError = ref('')
const form = reactive({ lead_name: '', email_id: '', mobile_no: '' })

const leads = createListResource({
	doctype: 'Lead',
	fields: ['name', 'lead_name', 'status', 'email_id', 'mobile_no'],
	orderBy: 'modified desc',
	pageLength: 50,
	auto: true,
})

const rows = computed(() => leads.data || [])

async function createLead() {
	saving.value = true
	formError.value = ''
	try {
		await call('event_bookings.portal.api.create_lead', { ...form })
		form.lead_name = ''
		form.email_id = ''
		form.mobile_no = ''
		showForm.value = false
		await leads.reload()
	} catch (e) {
		formError.value = e?.messages?.[0] || e?.message || 'Could not create lead'
	} finally {
		saving.value = false
	}
}
</script>
