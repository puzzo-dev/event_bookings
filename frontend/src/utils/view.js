import { computed } from 'vue'
import { useRoute } from 'vue-router'

export function usePortalView() {
	const route = useRoute()
	const view = computed(() => {
		const value = route.query.view
		return value === 'group_by' || value === 'kanban' ? value : 'list'
	})
	return { view }
}

export function optionList(options) {
	if (Array.isArray(options)) {
		return options.map((option) => option.value || option).filter(Boolean)
	}
	return String(options || '')
		.split('\n')
		.map((line) => line.trim())
		.filter(Boolean)
}

export function groupRows(rows, field, options = []) {
	const known = optionList(options)
	const extras = []
	for (const row of rows) {
		const value = row[field] || ''
		if (value && !known.includes(value) && !extras.includes(value)) extras.push(value)
	}
	const values = [...known, ...extras]
	if (!values.length) values.push('')
	return values.map((value) => ({
		group: value || 'Empty',
		collapsed: false,
		rows: rows.filter((row) => (row[field] || '') === value),
	}))
}
