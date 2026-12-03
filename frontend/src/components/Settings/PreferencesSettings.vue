<template>
	<div class="flex h-full flex-col gap-6 px-6 py-8 text-ink-gray-8">
		<div class="flex items-center justify-between px-2">
			<div class="flex flex-col gap-1">
				<h2 class="text-2xl-semibold leading-none">Preferences</h2>
				<p class="text-p-base text-ink-gray-6">
					Choose how you want to use the application.
				</p>
			</div>
			<Button label="Save" variant="solid" :loading="saving" :disabled="!dirty" @click="save" />
		</div>
		<div v-if="user" class="flex flex-col gap-8 px-2">
			<div class="flex flex-col gap-3">
				<div class="text-base-semibold text-ink-gray-9">Appearance</div>
				<ThemeSwitcher
					v-model="user.theme"
					label="Theme"
					description="Switch between light, dark, or system theme"
				/>
			</div>
			<div class="flex items-center justify-between gap-4">
				<div>
					<div class="text-base-medium text-ink-gray-8">Language</div>
					<div class="text-p-sm text-ink-gray-6">Change the language of the application.</div>
				</div>
				<FormControl v-model="user.language" class="w-56" type="select" :options="languages" />
			</div>
			<div class="flex items-center justify-between gap-4">
				<div>
					<div class="text-base-medium text-ink-gray-8">Time zone</div>
					<div class="text-p-sm text-ink-gray-6">Change the time zone of the application.</div>
				</div>
				<FormControl v-model="user.time_zone" class="w-56" type="select" :options="timezones" />
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { Button, FormControl, ThemeSwitcher, call, useTheme } from 'frappe-ui'
import { sessionStore } from '@/stores/session'
import { notifyError, notifySuccess } from '@/utils/notify'
import { deskThemeToPortal, portalThemeToDesk } from '@/utils/theme'

const session = sessionStore()
const { setTheme } = useTheme()
const user = ref(null)
const saved = ref({ language: '', time_zone: '', theme: 'system' })
const languages = ref([])
const timezones = ref([])
const saving = ref(false)

const dirty = computed(() => {
	if (!user.value) return false
	return (
		user.value.language !== saved.value.language ||
		user.value.time_zone !== saved.value.time_zone ||
		user.value.theme !== saved.value.theme
	)
})

async function load() {
	const [doc, langs, zones] = await Promise.all([
		call('frappe.client.get', { doctype: 'User', name: session.user }),
		call('frappe.client.get_list', {
			doctype: 'Language',
			fields: ['name', 'language_name'],
			limit_page_length: 100,
			order_by: 'language_name asc',
		}),
		call('frappe.core.doctype.user.user.get_timezones'),
	])
	const theme = deskThemeToPortal(doc.desk_theme)
	setTheme(theme)
	user.value = {
		language: doc.language || '',
		time_zone: doc.time_zone || '',
		theme,
	}
	saved.value = { ...user.value }
	languages.value = (langs || []).map((row) => ({
		label: row.language_name || row.name,
		value: row.name,
	}))
	timezones.value = (zones?.timezones || zones || []).map((zone) => ({
		label: zone,
		value: zone,
	}))
}

async function save() {
	if (!dirty.value) return
	saving.value = true
	try {
		const localeChanged =
			user.value.language !== saved.value.language ||
			user.value.time_zone !== saved.value.time_zone
		await call('frappe.core.doctype.user.user.switch_theme', {
			theme: portalThemeToDesk(user.value.theme),
		})
		if (localeChanged) {
			await call('frappe.client.set_value', {
				doctype: 'User',
				name: session.user,
				fieldname: {
					language: user.value.language,
					time_zone: user.value.time_zone,
				},
			})
		}
		saved.value = { ...user.value }
		notifySuccess('Preferences updated')
		if (localeChanged) {
			window.location.reload()
			return
		}
		saving.value = false
	} catch (e) {
		notifyError(e, 'Could not save preferences')
		saving.value = false
	}
}

onMounted(load)
</script>
