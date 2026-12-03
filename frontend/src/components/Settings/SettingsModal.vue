<template>
	<Dialog v-model:open="showSettings" size="5xl">
		<template #body>
			<div class="flex h-[calc(100vh_-_8rem)] bg-surface-gray-1">
				<div
					class="m-1 flex w-56 shrink-0 flex-col overflow-y-auto rounded-l-lg bg-surface-gray-1"
				>
					<div
						class="sticky top-0 z-10 my-[3px] flex h-7.5 cursor-pointer gap-1.5 bg-surface-gray-1 px-2 py-[7px] text-xs-medium text-ink-gray-5"
					>
						System
					</div>
					<nav class="space-y-[3px] px-1">
						<button
							v-for="item in tabs"
							:key="item.label"
							type="button"
							class="flex h-7 w-full items-center gap-2 rounded px-2 py-[7px]"
							:class="
								activeSettingsPage === item.label
									? 'bg-surface-elevation-3 shadow-sm'
									: 'hover:bg-surface-gray-3'
							"
							@click="activeSettingsPage = item.label"
						>
							<component :is="item.icon" class="size-4 shrink-0 text-ink-gray-7" />
							<span class="truncate text-p-sm text-ink-gray-8">{{ item.label }}</span>
						</button>
					</nav>
				</div>
				<div class="flex flex-1 flex-col overflow-y-auto bg-surface-elevation-2">
					<DefaultsPanel v-if="activeSettingsPage === 'Defaults'" />
					<GooglePanel v-else />
				</div>
			</div>
		</template>
	</Dialog>
</template>

<script setup>
import { Dialog } from 'frappe-ui'
import LucideSettings from '~icons/lucide/settings'
import LucideStar from '~icons/lucide/star'
import { showSettings, activeSettingsPage } from '@/composables/settings'
import DefaultsPanel from './DefaultsPanel.vue'
import GooglePanel from './GooglePanel.vue'

const tabs = [
	{ label: 'Defaults', icon: LucideSettings },
	{ label: 'Google Reviews', icon: LucideStar },
]
</script>
