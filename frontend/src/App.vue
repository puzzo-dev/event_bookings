<template>
	<FrappeUIProvider>
	<div v-if="session.isLoggedIn" class="flex h-screen w-screen overflow-hidden">
		<AppSidebar />
		<SettingsModal />
		<div class="flex h-full min-w-0 flex-1 flex-col overflow-hidden bg-surface-base">
			<div class="flex shrink-0 border-b border-outline-gray-1 pr-5">
				<div id="app-header" class="min-w-0 flex-1" />
			</div>
			<div class="flex min-h-0 flex-1 flex-col overflow-auto">
				<router-view />
			</div>
		</div>
	</div>
	<div v-else class="flex h-screen items-center justify-center bg-surface-base text-ink-gray-6">
		Redirecting to login…
	</div>
	</FrappeUIProvider>
</template>

<script setup>
import AppSidebar from '@/components/AppSidebar.vue'
import SettingsModal from '@/components/Settings/SettingsModal.vue'
import { FrappeUIProvider } from 'frappe-ui'
import { sessionStore } from '@/stores/session'

const session = sessionStore()
</script>
