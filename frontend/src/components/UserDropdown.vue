<template>
	<Dropdown :options="dropdownItems">
		<template #default="{ open }">
			<button
				type="button"
				class="flex h-12 items-center rounded-md py-2 duration-300 ease-in-out"
				:class="
					isCollapsed
						? 'w-auto px-0'
						: open
							? 'w-full px-2 bg-surface-elevation-3 shadow-sm'
							: 'w-full px-2 hover:bg-surface-gray-2'
				"
			>
				<img
					:src="logoUrl"
					alt="Events Management"
					class="h-8 w-8 shrink-0 rounded object-cover"
				/>
				<div
					class="flex flex-1 flex-col truncate text-left duration-300 ease-in-out"
					:class="
						isCollapsed
							? 'ml-0 w-0 overflow-hidden opacity-0'
							: 'ml-2 w-auto opacity-100'
					"
				>
					<div class="truncate text-base font-medium leading-none text-ink-gray-9">
						Events Management
					</div>
					<div class="mt-1 truncate text-sm leading-none text-ink-gray-7">
						{{ session.fullName || session.user }}
					</div>
				</div>
				<div
					class="duration-300 ease-in-out"
					:class="
						isCollapsed
							? 'ml-0 w-0 overflow-hidden opacity-0'
							: 'ml-2 w-auto opacity-100'
					"
				>
					<FeatherIcon
						name="chevron-down"
						class="h-4 w-4 text-ink-gray-5"
						aria-hidden="true"
					/>
				</div>
			</button>
		</template>
	</Dropdown>
</template>

<script setup>
import { computed } from 'vue'
import { Dropdown, FeatherIcon } from 'frappe-ui'
import { sessionStore } from '@/stores/session'
import { useApps } from '@/composables/useApps'
import { showSettings, activeSettingsPage } from '@/composables/settings'

defineProps({
	isCollapsed: { type: Boolean, default: false },
})

const session = sessionStore()
const { appsMenuOption } = useApps()
const logoUrl = '/assets/event_bookings/images/app-icon.svg'

const canOpenSettings = computed(() =>
	session.roles.some((r) =>
		['System Manager', 'Event Manager'].includes(r),
	),
)

const dropdownItems = computed(() => {
	const items = [appsMenuOption.value]

	if (canOpenSettings.value) {
		items.push({
			label: 'Settings',
			icon: 'lucide-settings',
			onClick: () => {
				activeSettingsPage.value = 'Defaults'
				showSettings.value = true
			},
		})
	}

	items.push({
		group: 'Danger',
		hideLabel: true,
		items: [
			{
				label: 'Log out',
				icon: 'lucide-log-out',
				onClick: () => session.logout(),
			},
		],
	})

	return items
})
</script>
