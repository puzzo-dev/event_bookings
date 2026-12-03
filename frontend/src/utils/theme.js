export function deskThemeToPortal(theme) {
	if (theme === 'Dark') return 'dark'
	if (theme === 'Light') return 'light'
	return 'system'
}

export function portalThemeToDesk(theme) {
	if (theme === 'dark') return 'Dark'
	if (theme === 'light') return 'Light'
	return 'Automatic'
}
