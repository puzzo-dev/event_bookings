import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

function readExpanded() {
	try {
		const raw = localStorage.getItem('events_portal_sidebar_expanded')
		if (raw === null) return true
		return raw === 'true'
	} catch {
		return true
	}
}

export const useSidebarStore = defineStore('events-portal-sidebar', () => {
	const isExpanded = ref(readExpanded())

	const width = computed(() => (isExpanded.value ? '15rem' : '3rem'))

	function toggleExpanded(state) {
		isExpanded.value = typeof state === 'boolean' ? state : !isExpanded.value
		try {
			localStorage.setItem(
				'events_portal_sidebar_expanded',
				String(isExpanded.value),
			)
		} catch {
			/* ignore */
		}
	}

	return { isExpanded, width, toggleExpanded }
})
