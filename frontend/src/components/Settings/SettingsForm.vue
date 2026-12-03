<template>
	<div class="flex h-full flex-col gap-6 px-6 py-8 text-ink-gray-8">
		<div class="flex justify-between px-2">
			<div class="flex flex-col gap-1">
				<h2 class="h-5 text-2xl-semibold leading-none">{{ section?.label || 'Settings' }}</h2>
				<p class="text-p-base text-ink-gray-6">
					Fields come from Event Booking Settings. Add a custom field on that DocType and it shows up here.
				</p>
			</div>
			<Button
				v-if="!readOnly"
				label="Save"
				variant="solid"
				:loading="saving"
				:disabled="!dirty"
				@click="save"
			/>
		</div>
		<div class="flex flex-1 flex-col gap-4 overflow-y-auto px-2">
			<DocField
				v-for="field in section?.fields || []"
				:key="field.fieldname"
				:field="field"
				:model="form"
				:disabled="readOnly"
			/>
			<Button
				v-if="hasGoogle && !readOnly"
				variant="subtle"
				label="Sync Google reviews now"
				:loading="syncing"
				@click="syncGoogle"
			/>
			<p v-if="form.google_reviews_last_synced" class="text-p-sm text-ink-gray-5">
				Last synced: {{ form.google_reviews_last_synced }}
			</p>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Button, call } from 'frappe-ui'
import DocField from '@/components/DocField.vue'
import { sessionStore } from '@/stores/session'
import { notifyError, notifySuccess } from '@/utils/notify'

const props = defineProps({
	section: { type: Object, default: null },
})

const session = sessionStore()
const readOnly = computed(
	() => !session.roles.some((role) => ['System Manager', 'Event Manager'].includes(role)),
)
const form = reactive({})
const original = ref('')
const saving = ref(false)
const syncing = ref(false)

const dirty = computed(() => JSON.stringify(form) !== original.value)
const hasGoogle = computed(() =>
	(props.section?.fields || []).some((field) => field.fieldname === 'google_business_location_id'),
)

async function load() {
	const data = await call('event_bookings.portal.settings.get_settings')
	Object.assign(form, data)
	form.google_business_profile_token = ''
	original.value = JSON.stringify(form)
}

async function save() {
	saving.value = true
	try {
		const payload = { ...form }
		if (!payload.google_business_profile_token) {
			delete payload.google_business_profile_token
		}
		const data = await call('event_bookings.portal.settings.save_settings', { doc: payload })
		Object.assign(form, data)
		form.google_business_profile_token = ''
		original.value = JSON.stringify(form)
		notifySuccess('Settings saved')
	} catch (e) {
		notifyError(e, 'Save failed')
	} finally {
		saving.value = false
	}
}

async function syncGoogle() {
	syncing.value = true
	try {
		const result = await call('event_bookings.portal.settings.sync_google_reviews')
		if (result.error) notifyError(result.error)
		else notifySuccess(result.reason || `Synced ${result.synced || 0} new`)
		await load()
	} catch (e) {
		notifyError(e, 'Sync failed')
	} finally {
		syncing.value = false
	}
}

onMounted(load)
</script>
