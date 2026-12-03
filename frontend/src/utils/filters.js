/** ListFilter emits { field: [operator, value] }. Like needs SQL wildcards. */
export function toFrappeFilters(dict) {
	const out = {}
	for (const [fieldname, spec] of Object.entries(dict || {})) {
		if (!Array.isArray(spec) || spec.length < 2) continue
		let [operator, value] = spec
		if (value === '' || value == null) continue
		if (operator === 'like' || operator === 'not like') {
			const text = String(value)
			value = text.includes('%') ? text : `%${text}%`
		}
		out[fieldname] = [operator, value]
	}
	return out
}
