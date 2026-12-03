import { defineStore } from 'pinia'

export const sessionStore = defineStore('event-bookings-session', {
	state: () => ({
		// frappe-ui jinjaBootData flattens boot keys onto window.*
		user: window.session_user || window.boot?.session_user || null,
		fullName:
			window.user_fullname ||
			window.boot?.user_fullname ||
			window.session_user ||
			null,
		roles: window.user_roles || window.boot?.user_roles || [],
	}),
	getters: {
		isLoggedIn: (state) => !!(state.user && state.user !== 'Guest'),
		canWriteBookings: (state) =>
			state.roles.some((r) =>
				['System Manager', 'Event Manager', 'Sales Manager', 'Sales User'].includes(r),
			),
		isReadOnly: (state) =>
			state.roles.includes('Event Assistant') &&
			!state.roles.some((r) =>
				['System Manager', 'Event Manager', 'Sales Manager', 'Sales User'].includes(r),
			),
	},
	actions: {
		initialize() {
			if (!this.isLoggedIn) {
				window.location.href = `/login?redirect-to=${encodeURIComponent('/events-portal')}`
			}
		},
		logout() {
			window.location.href = '/api/method/logout'
		},
	},
})

