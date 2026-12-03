<template>
	<Checkbox
		v-if="field.fieldtype === 'Check'"
		:model-value="!!model[field.fieldname]"
		:label="field.label"
		:description="field.description"
		:disabled="disabled || !!field.read_only"
		@update:model-value="setValue"
	/>
	<FormControl
		v-else-if="field.fieldtype === 'Select'"
		:model-value="model[field.fieldname] || ''"
		type="select"
		:label="field.label"
		:options="field.options || []"
		:description="field.description"
		:required="!!field.reqd"
		:disabled="disabled || !!field.read_only"
		@update:model-value="setValue"
	/>
	<FormControl
		v-else-if="isLink"
		:model-value="model[field.fieldname] || ''"
		type="select"
		:label="field.label"
		:options="linkOptions"
		:description="field.description"
		:required="!!field.reqd"
		:disabled="disabled || !!field.read_only || !linkDoctype"
		@update:model-value="setValue"
	/>
	<FormControl
		v-else
		:model-value="model[field.fieldname]"
		:type="inputType"
		:label="field.label"
		:description="field.description"
		:placeholder="field.placeholder"
		:required="!!field.reqd"
		:disabled="disabled || !!field.read_only"
		@update:model-value="setValue"
	/>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { Checkbox, FormControl, call } from 'frappe-ui'

const props = defineProps({
	field: { type: Object, required: true },
	model: { type: Object, required: true },
	disabled: { type: Boolean, default: false },
})

const linkOptions = ref([])

const isLink = computed(() =>
	['Link', 'Dynamic Link'].includes(props.field.fieldtype),
)

const linkDoctype = computed(() => {
	if (props.field.fieldtype === 'Link') return props.field.options || ''
	if (props.field.fieldtype === 'Dynamic Link') {
		return props.model[props.field.options] || ''
	}
	return ''
})

const inputType = computed(() => {
	const type = props.field.fieldtype
	if (['Int', 'Float', 'Currency', 'Percent'].includes(type)) return 'number'
	if (['Text', 'Small Text', 'Long Text', 'Text Editor'].includes(type)) return 'textarea'
	if (type === 'Date') return 'date'
	if (type === 'Time') return 'time'
	if (type === 'Datetime') return 'datetime'
	if (type === 'Password') return 'password'
	if (type === 'Email') return 'email'
	return 'text'
})

function setValue(value) {
	props.model[props.field.fieldname] = value
}

async function loadLinks() {
	if (!isLink.value || !linkDoctype.value) {
		linkOptions.value = []
		return
	}
	const rows = await call('event_bookings.portal.form_layout.search_link', {
		doctype: linkDoctype.value,
		limit: 50,
	})
	const options = rows || []
	const current = props.model[props.field.fieldname]
	if (current && !options.some((row) => row.value === current)) {
		options.unshift({ label: current, value: current })
	}
	linkOptions.value = options
}

watch(linkDoctype, (next, prev) => {
	if (props.field.fieldtype === 'Dynamic Link' && prev && next !== prev) {
		props.model[props.field.fieldname] = ''
	}
	loadLinks()
})

onMounted(loadLinks)
</script>
