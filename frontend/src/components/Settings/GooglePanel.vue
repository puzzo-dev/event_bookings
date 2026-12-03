<template>
	<div class="flex h-full flex-col gap-6 px-6 py-8 text-ink-gray-8">
		<div class="flex justify-between px-2">
			<div class="flex flex-col gap-1">
				<h2 class="h-5 text-2xl-semibold leading-none">Google Reviews</h2>
				<p class="text-p-base text-ink-gray-6">
					Pull Business Profile reviews into Booking Review. The token is stored as a
					password and is never shown again.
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
					<div class="truncate text-p-base-medium text-ink-gray-7">Location ID</div>
					<div class="text-p-sm text-ink-gray-5">
						accounts/{accountId}/locations/{locationId}
					</div>
				</div>
				<FormControl
					v-model="form.google_business_location_id"
					type="text"
					class="w-72"
				/>
			</div>
			<div class="flex items-center justify-between gap-4 px-2 py-3">
				<div class="flex flex-col">
					<div class="truncate text-p-base-medium text-ink-gray-7">Access token</div>
					<div class="text-p-sm text-ink-gray-5">
						{{ form.has_google_token ? 'A token is saved. Leave blank to keep it.' : 'Paste the OAuth access token.' }}
					</div>
				</div>
				<FormControl
					v-model="form.google_business_profile_token"
					type="password"
					class="w-72"
				/>
			</div>
			<div class="mx-2 h-px border-t border-outline-gray-2" />
			<div class="flex items-center justify-between gap-4 px-2 py-3">
				<div class="text-p-sm text-ink-gray-5">
					{{ form.google_reviews_last_synced ? `Last synced ${form.google_reviews_last_synced}` : 'Not synced yet.' }}
				</div>
				<Button variant="subtle" label="Sync now" :loading="syncing" @click="sync" />
			</div>
		</div>
		<p v-if="message" class="px-2 text-p-sm text-ink-gray-6">{{ message }}</p>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, FormControl, call } from 'frappe-ui'

const form = reactive({
	google_business_location_id: '',
	google_business_profile_token: '',
	google_reviews_last_synced: '',
	has_google_token: false,
})
const original = ref('')
const saving = ref(false)
const syncing = ref(false)
const message = ref('')

const dirty = computed(
	() =>
		form.google_business_location_id !== JSON.parse(original.value || '{}').google_business_location_id ||
		!!form.google_business_profile_token,
)

async function load() {
	const data = await call('event_bookings.portal.settings.get_settings')
	form.google_business_location_id = data.google_business_location_id || ''
	form.google_reviews_last_synced = data.google_reviews_last_synced || ''
	form.has_google_token = !!data.has_google_token
	form.google_business_profile_token = ''
	original.value = JSON.stringify({
		google_business_location_id: form.google_business_location_id,
	})
}

async function save() {
	saving.value = true
	message.value = ''
	try {
		const doc = { google_business_location_id: form.google_business_location_id }
		if (form.google_business_profile_token) {
			doc.google_business_profile_token = form.google_business_profile_token
		}
		await call('event_bookings.portal.settings.save_settings', { doc })
		message.value = 'Saved.'
		await load()
	} catch (e) {
		message.value = e?.messages?.[0] || e?.message || 'Save failed'
	} finally {
		saving.value = false
	}
}

async function sync() {
	syncing.value = true
	message.value = ''
	try {
		const result = await call('event_bookings.portal.settings.sync_google_reviews')
		message.value = result.error || result.reason || `Synced ${result.synced || 0}, updated ${result.updated || 0}.`
		await load()
	} catch (e) {
		message.value = e?.messages?.[0] || e?.message || 'Sync failed'
	} finally {
		syncing.value = false
	}
}

onMounted(load)
</script>
