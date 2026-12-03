<template>
	<div v-if="table" class="space-y-3">
		<h2 class="text-base font-semibold text-ink-gray-9">{{ table.label }}</h2>
		<div
			v-for="(row, idx) in rows"
			:key="idx"
			class="grid items-end gap-2"
			:style="{ gridTemplateColumns: `repeat(${Math.max(table.fields.length, 1)}, minmax(0, 1fr)) auto` }"
		>
			<DocField
				v-for="field in table.fields"
				:key="field.fieldname"
				:field="field"
				:model="row"
				:disabled="disabled"
			/>
			<Button
				variant="subtle"
				label="Remove"
				:disabled="disabled"
				@click="rows.splice(idx, 1)"
			/>
		</div>
		<Button variant="subtle" label="Add line" :disabled="disabled" @click="addRow" />
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { Button } from 'frappe-ui'
import DocField from './DocField.vue'

const props = defineProps({
	table: { type: Object, required: true },
	disabled: { type: Boolean, default: false },
})

const rows = defineModel({ type: Array, default: () => [] })

const blank = computed(() => {
	const row = {}
	for (const field of props.table.fields || []) {
		row[field.fieldname] = field.fieldtype === 'Check' ? 0 : ''
	}
	if ('qty' in row) row.qty = 1
	return row
})

function addRow() {
	rows.value.push({ ...blank.value })
}
</script>
