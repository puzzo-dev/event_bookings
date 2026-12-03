/** Desk path prefix — /app on Frappe v15, /desk on v16+. */
export function deskBase() {
	return (
		window.desk_base ||
		window.boot?.desk_base ||
		(String(window.frappe_version || window.boot?.frappe_version || '').startsWith('15.')
			? '/app'
			: '/desk')
	)
}

export function deskUrl(doctypeRoute, name) {
	const base = deskBase().replace(/\/$/, '')
	const path = `${doctypeRoute}/${encodeURIComponent(name)}`.replace(/^\//, '')
	return `${base}/${path}`
}
