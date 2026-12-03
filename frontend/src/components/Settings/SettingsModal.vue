<template>
	<Dialog v-model:open="showSettings" size="5xl">
		<template #body>
			<div class="flex h-[calc(100vh_-_8rem)] bg-surface-gray-1">
				<div
					class="m-1 flex w-56 shrink-0 flex-col overflow-y-auto rounded-l-lg bg-surface-gray-1"
				>
					<div
						class="sticky top-0 z-10 my-[3px] flex h-7.5 bg-surface-gray-1 px-2 py-[7px] text-xs-medium text-ink-gray-5"
					>
						Account
					</div>
					<nav class="space-y-[3px] px-1">
						<button
							v-for="item in accountTabs"
							:key="item.id"
							type="button"
							class="flex h-7 w-full items-center rounded px-2 py-[7px]"
							:class="
								page === item.id
									? 'bg-surface-elevation-3 shadow-sm'
									: 'hover:bg-surface-gray-3'
							"
							@click="page = item.id"
						>
							<span class="truncate text-p-sm text-ink-gray-8">{{ item.label }}</span>
						</button>
					</nav>
					<div
						class="sticky top-0 z-10 my-[3px] mt-3 flex h-7.5 bg-surface-gray-1 px-2 py-[7px] text-xs-medium text-ink-gray-5"
					>
						System
					</div>
					<nav class="space-y-[3px] px-1">
						<button
							v-for="(section, index) in sections"
							:key="section.label + index"
							type="button"
							class="flex h-7 w-full items-center rounded px-2 py-[7px]"
							:class="
								page === index
									? 'bg-surface-elevation-3 shadow-sm'
									: 'hover:bg-surface-gray-3'
							"
							@click="page = index"
						>
							<span class="truncate text-p-sm text-ink-gray-8">
								{{ section.label || 'General' }}
							</span>
						</button>
					</nav>
				</div>
				<div class="flex flex-1 flex-col overflow-y-auto bg-surface-elevation-2">
					<ProfileSettings v-if="page === 'profile'" />
					<PreferencesSettings v-else-if="page === 'preferences'" />
					<SettingsForm v-else :section="sections[page]" />
				</div>
			</div>
		</template>
	</Dialog>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { Dialog, call } from 'frappe-ui'
import { showSettings } from '@/composables/settings'
import ProfileSettings from './ProfileSettings.vue'
import PreferencesSettings from './PreferencesSettings.vue'
import SettingsForm from './SettingsForm.vue'

const accountTabs = [
	{ id: 'profile', label: 'Profile' },
	{ id: 'preferences', label: 'Preferences' },
]
const page = ref('profile')
const sections = ref([])

onMounted(async () => {
	const layout = await call('event_bookings.portal.form_layout.get_form_layout', {
		doctype: 'Event Booking Settings',
	})
	sections.value = (layout?.sections || []).map((section) => ({
		label: section.label,
		fields: section.columns.flatMap((column) => column.fields),
	}))
})
</script>
