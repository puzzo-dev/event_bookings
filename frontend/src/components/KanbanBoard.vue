<template>
	<div class="flex min-h-0 flex-1 gap-3 overflow-x-auto px-5 pb-4">
		<section
			v-for="column in columns"
			:key="column.name"
			class="flex max-h-full w-72 shrink-0 flex-col gap-2 rounded-lg bg-surface-gray-2 p-2.5"
			@dragover.prevent
			@drop="onDrop(column.name)"
		>
			<div class="flex items-center justify-between px-1 text-base text-ink-gray-9">
				<span>{{ column.name }}</span>
				<span class="text-ink-gray-5">{{ column.rows.length }}</span>
			</div>
			<div class="flex min-h-24 flex-1 flex-col gap-2 overflow-y-auto">
				<component
					:is="cardTo(row) ? 'router-link' : 'div'"
					v-for="row in column.rows"
					:key="row.name"
					:to="cardTo(row) || undefined"
					draggable="true"
					class="cursor-grab rounded-lg border border-outline-gray-1 bg-surface-base px-3.5 pb-2.5 pt-3 text-base text-ink-gray-9"
					@dragstart="dragging = row.name"
				>
					<slot :row="row">
						<div class="truncate font-medium">{{ row[titleField] || row.name }}</div>
						<div
							v-for="line in lines"
							:key="line"
							class="mt-1 truncate text-sm text-ink-gray-6"
						>
							{{ row[line] || '—' }}
						</div>
					</slot>
				</component>
			</div>
		</section>
	</div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { optionList } from '@/utils/view'

const props = defineProps({
	rows: { type: Array, default: () => [] },
	field: { type: String, required: true },
	options: { type: [Array, String], default: () => [] },
	titleField: { type: String, default: 'name' },
	lines: { type: Array, default: () => [] },
	to: { type: Function, default: null },
})

const emit = defineEmits(['move'])
const dragging = ref('')

const columns = computed(() => {
	const known = optionList(props.options)
	const extras = []
	for (const row of props.rows) {
		const value = row[props.field] || ''
		if (value && !known.includes(value) && !extras.includes(value)) extras.push(value)
	}
	const values = [...known, ...extras]
	if (!values.length) values.push('')
	return values.map((value) => ({
		name: value || 'Empty',
		rows: props.rows.filter((row) => (row[props.field] || '') === value),
	}))
})

function cardTo(row) {
	return props.to ? props.to(row) : null
}

function onDrop(value) {
	const name = dragging.value
	dragging.value = ''
	if (!name) return
	const row = props.rows.find((item) => item.name === name)
	if (!row || (row[props.field] || '') === value || (value === 'Empty' && !row[props.field])) return
	emit('move', { name, value: value === 'Empty' ? '' : value })
}
</script>
