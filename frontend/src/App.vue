<template>
	<div
		v-if="session.isLoggedIn"
		class="flex h-screen w-screen overflow-hidden"
	>
		<AppSidebar />
		<SettingsModal />
		<div class="flex h-full min-w-0 flex-1 flex-col overflow-auto bg-surface-base">
			<header
				class="flex h-12 shrink-0 items-center justify-between border-b border-outline-gray-1 bg-surface-white px-4"
			>
				<div class="text-base font-medium text-ink-gray-9">
					{{ pageTitle }}
				</div>
			</header>
			<main class="flex-1 overflow-auto p-4 md:p-6">
				<router-view />
			</main>
		</div>
	</div>
	<div
		v-else
		class="flex h-screen items-center justify-center text-ink-gray-6"
	>
		Redirecting to login…
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppSidebar from '@/components/AppSidebar.vue'
import SettingsModal from '@/components/Settings/SettingsModal.vue'
import { sessionStore } from '@/stores/session'

const session = sessionStore()
const route = useRoute()
const pageTitle = computed(() => route.meta.title || 'Events Management')
</script>
