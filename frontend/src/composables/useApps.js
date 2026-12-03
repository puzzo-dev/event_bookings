import { computed, h, markRaw } from 'vue'
import { createResource } from 'frappe-ui'
import AppsIcon from '@/components/Icons/AppsIcon.vue'

const deskApp = {
	name: 'frappe',
	logo: '/assets/frappe/images/framework.png',
	title: 'Desk',
	route: '/desk',
}

/**
 * Apps switcher matching Helpdesk/CRM: Desk first, then sibling apps
 * (excluding Events Management itself), as a Dropdown submenu.
 */
export function useApps() {
	const resource = createResource({
		url: 'frappe.apps.get_apps',
		cache: 'events-portal-apps',
		auto: true,
		transform: (data) => {
			const apps = [deskApp]
			for (const app of data || []) {
				if (app.name === 'event_bookings') continue
				apps.push({
					name: app.name,
					logo: app.logo,
					title: app.title,
					route: app.route,
				})
			}
			return apps
		},
	})

	const apps = computed(() => resource.data || [])

	const appsMenuOption = computed(() => ({
		label: 'Apps',
		icon: markRaw(AppsIcon),
		submenu: apps.value.map((app) => ({
			label: app.title,
			icon: h('img', { class: 'size-5 rounded', src: app.logo }),
			onClick: () => {
				window.location.href = app.route
			},
		})),
	}))

	return { apps, appsMenuOption }
}
