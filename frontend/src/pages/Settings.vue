<template>
	<div class="mx-auto max-w-3xl space-y-4">
		<div>
			<h1 class="text-xl font-semibold text-gray-900">Settings</h1>
			<p class="mt-1 text-sm text-gray-600">
				Event Booking Settings for the portal — tax, customers, Google reviews.
			</p>
		</div>

		<div
			v-if="loadError"
			class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
		>
			{{ loadError }}
		</div>

		<form
			v-else
			class="space-y-6 rounded-xl border border-gray-200 bg-white p-4 md:p-6"
			@submit.prevent="save"
		>
			<section class="space-y-3">
				<h2 class="text-base font-semibold text-gray-900">Defaults</h2>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Default Customer Group</span>
					<input
						v-model="form.default_customer_group"
						list="portal-customer-groups"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
					<datalist id="portal-customer-groups">
						<option v-for="g in customerGroups" :key="g" :value="g" />
					</datalist>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">
						Default Sales Taxes and Charges Template
					</span>
					<input
						v-model="form.default_sales_taxes_and_charges_template"
						list="portal-tax-templates"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:disabled="readOnly"
					/>
					<datalist id="portal-tax-templates">
						<option v-for="t in taxTemplates" :key="t" :value="t" />
					</datalist>
				</label>
			</section>

			<section class="space-y-3 border-t border-gray-100 pt-4">
				<h2 class="text-base font-semibold text-gray-900">Google Business Profile</h2>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Location ID</span>
					<input
						v-model="form.google_business_location_id"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						placeholder="accounts/…/locations/…"
						:disabled="readOnly"
					/>
				</label>
				<label class="block text-sm">
					<span class="mb-1 block text-gray-700">Access token</span>
					<input
						v-model="form.google_business_profile_token"
						type="password"
						autocomplete="new-password"
						class="w-full rounded-md border border-gray-300 px-3 py-2"
						:placeholder="
							form.has_google_token
								? 'Token saved — leave blank to keep'
								: 'Paste OAuth access token'
						"
						:disabled="readOnly"
					/>
				</label>
				<p v-if="form.google_reviews_last_synced" class="text-xs text-gray-500">
					Last synced: {{ form.google_reviews_last_synced }}
				</p>
				<Button
					v-if="!readOnly"
					variant="subtle"
					type="button"
					:loading="syncing"
					@click="syncGoogle"
				>
					Sync Google reviews now
				</Button>
			</section>

			<div
				v-if="saveError"
				class="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
			>
				{{ saveError }}
			</div>
			<div
				v-if="saveOk"
				class="rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-900"
			>
				{{ saveOk }}
			</div>

			<Button v-if="!readOnly" variant="solid" type="submit" :loading="saving">
				Save settings
			</Button>
		</form>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, call } from 'frappe-ui'
import { sessionStore } from '../stores/session'

const session = sessionStore()
const readOnly = computed(
	() =>
		!session.roles.some((r) => ['System Manager', 'Event Manager'].includes(r)),
)

const form = reactive({
	default_customer_group: '',
	default_sales_taxes_and_charges_template: '',
	google_business_location_id: '',
	google_business_profile_token: '',
	google_reviews_last_synced: '',
	has_google_token: false,
})

const customerGroups = ref([])
const taxTemplates = ref([])
const saving = ref(false)
const syncing = ref(false)
const loadError = ref('')
const saveError = ref('')
const saveOk = ref('')

async function load() {
	loadError.value = ''
	try {
		const data = await call('event_bookings.portal.settings.get_settings')
		Object.assign(form, data)
		form.google_business_profile_token = ''
		const [groups, taxes] = await Promise.all([
			call('event_bookings.portal.settings.lookup', {
				doctype: 'Customer Group',
				limit: 50,
			}),
			call('event_bookings.portal.settings.lookup', {
				doctype: 'Sales Taxes and Charges Template',
				limit: 50,
			}),
		])
		customerGroups.value = (groups || []).map((r) => r.value)
		taxTemplates.value = (taxes || []).map((r) => r.value)
	} catch (e) {
		loadError.value = e?.messages?.[0] || e?.message || 'Could not load settings'
	}
}

async function save() {
	saving.value = true
	saveError.value = ''
	saveOk.value = ''
	try {
		const payload = { ...form }
		if (!payload.google_business_profile_token) {
			delete payload.google_business_profile_token
		}
		const data = await call('event_bookings.portal.settings.save_settings', {
			doc: payload,
		})
		Object.assign(form, data)
		form.google_business_profile_token = ''
		saveOk.value = 'Settings saved.'
	} catch (e) {
		saveError.value = e?.messages?.[0] || e?.message || 'Save failed'
	} finally {
		saving.value = false
	}
}

async function syncGoogle() {
	syncing.value = true
	saveError.value = ''
	saveOk.value = ''
	try {
		const result = await call('event_bookings.portal.settings.sync_google_reviews')
		if (result.error) {
			saveError.value = result.error
		} else if (result.skipped) {
			saveOk.value = result.reason || 'Sync skipped'
		} else {
			saveOk.value = `Synced ${result.synced || 0} new, updated ${result.updated || 0}.`
		}
		await load()
	} catch (e) {
		saveError.value = e?.messages?.[0] || e?.message || 'Sync failed'
	} finally {
		syncing.value = false
	}
}

onMounted(load)
</script>
