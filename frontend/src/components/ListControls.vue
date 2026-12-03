<template>
	<div class="flex items-center justify-between gap-2 px-5 py-4">
		<div class="quick-filters flex min-h-8 min-w-0 flex-1 items-center overflow-x-auto overflow-y-hidden">
			<div v-for="field in fields" :key="field.fieldname" class="mx-1 min-w-36 shrink-0">
				<FormControl
					v-if="field.fieldtype === 'Select'"
					v-model="quick[field.fieldname]"
					type="select"
					:options="selectOptions(field)"
				/>
				<FormControl
					v-else
					v-model="quick[field.fieldname]"
					type="text"
					:placeholder="field.label"
				/>
			</div>
		</div>
		<div class="h-7 shrink-0 border-l border-outline-gray-2" />
		<div class="flex shrink-0 items-center gap-2">
			<Button
				:tooltip="'Refresh'"
				icon="refresh-cw"
				:loading="loading"
				@click="emit('refresh')"
			/>
			<Dropdown v-if="view !== 'list' && groupFields.length" :options="groupOptions">
				<Button :label="`Group By: ${groupLabel}`" icon-right="chevron-down" />
			</Dropdown>
			<ListFilter v-if="docfields.length" v-model="filters" :docfields="docfields" />
			<Dropdown v-if="view !== 'kanban' && sortFields.length" :options="sortOptions">
				<Button label="Sort">
					<template #prefix>
						<svg class="h-4 w-4" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
							<path
								fill-rule="evenodd"
								d="M5.5 3.5a.5.5 0 0 0-1 0v7.793L2.878 9.672a.5.5 0 0 0-.707.707l2.475 2.475a.5.5 0 0 0 .708-.007l2.474-2.468a.5.5 0 0 0-.707-.707L5.5 11.293V3.5Zm5.87-.337A.5.5 0 0 0 11 3a.5.5 0 0 0-.354.146L8.171 5.621a.5.5 0 1 0 .707.707L10.5 4.706V12.5a.5.5 0 0 0 1 0V4.708l1.621 1.62a.5.5 0 0 0 .707-.707L11.37 3.163Z"
							/>
						</svg>
					</template>
					<template v-if="sort" #suffix>
						<span
							class="flex h-5 w-5 items-center justify-center rounded-[5px] bg-surface-base text-xs-medium text-ink-gray-8 shadow-sm"
						>
							1
						</span>
					</template>
				</Button>
			</Dropdown>
			<Popover v-if="view !== 'kanban' && labeledColumns.length">
				<template #target="{ togglePopover }">
					<Button label="Columns" @click="togglePopover">
						<template #prefix>
							<svg class="h-4 w-4" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
								<path
									fill-rule="evenodd"
									d="M8.075 1.5H3A2.5 2.5 0 0 0 .5 4v8A2.5 2.5 0 0 0 3 14.5h5.075a.6.6 0 0 1 .85 0H13A2.5 2.5 0 0 0 15.5 12V4A2.5 2.5 0 0 0 13 1.5H8.075ZM7.5 2.5H3A1.5 1.5 0 0 0 1.5 4v8A1.5 1.5 0 0 0 3 13.5h4.5V2.5Zm1 11H13A1.5 1.5 0 0 0 14.5 12V4A1.5 1.5 0 0 0 13 2.5H8.5V13.5Z"
								/>
							</svg>
						</template>
					</Button>
				</template>
				<template #body>
					<div
						class="my-2 min-w-44 rounded-lg bg-surface-elevation-2 p-1.5 shadow-2xl ring-1 ring-black ring-opacity-5"
					>
						<button
							v-for="column in labeledColumns"
							:key="column.key"
							type="button"
							class="flex w-full items-center gap-2 rounded px-2 py-1.5 text-left text-base text-ink-gray-8 hover:bg-surface-gray-2"
							@click="toggleColumn(column.key)"
						>
							<span class="grid size-4 place-items-center text-ink-gray-7">
								<svg
									v-if="visible.includes(column.key)"
									class="size-4"
									viewBox="0 0 16 16"
									fill="none"
									aria-hidden="true"
								>
									<path
										d="M3.5 8.5 6.5 11.5 12.5 4.5"
										stroke="currentColor"
										stroke-width="1.6"
										stroke-linecap="round"
										stroke-linejoin="round"
									/>
								</svg>
							</span>
							{{ column.label }}
						</button>
					</div>
				</template>
			</Popover>
		</div>
	</div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'
import { Button, Dropdown, FormControl, ListFilter, Popover } from 'frappe-ui'

const props = defineProps({
	fields: { type: Array, default: () => [] },
	docfields: { type: Array, default: () => [] },
	columns: { type: Array, default: () => [] },
	sortFields: { type: Array, default: () => [] },
	groupFields: { type: Array, default: () => [] },
	view: { type: String, default: 'list' },
	loading: { type: Boolean, default: false },
})

const filters = defineModel('filters', { type: Object, default: () => ({}) })
const visible = defineModel('visible', { type: Array, default: () => [] })
const sort = defineModel('sort', { type: String, default: '' })
const groupBy = defineModel('groupBy', { type: String, default: '' })

const emit = defineEmits(['refresh'])

const quick = reactive({})

watch(
	() => props.fields,
	(fields) => {
		for (const field of fields) {
			if (!(field.fieldname in quick)) quick[field.fieldname] = ''
		}
	},
	{ immediate: true },
)

watch(
	quick,
	() => {
		const next = { ...filters.value }
		for (const field of props.fields) {
			const value = (quick[field.fieldname] || '').trim()
			if (!value) delete next[field.fieldname]
			else if (field.fieldtype === 'Select' || field.fieldtype === 'Link')
				next[field.fieldname] = ['=', value]
			else next[field.fieldname] = ['like', value]
		}
		filters.value = next
	},
	{ deep: true },
)

const labeledColumns = computed(() => props.columns.filter((column) => column.label))

const groupLabel = computed(
	() => props.groupFields.find((field) => field.fieldname === groupBy.value)?.label || 'Status',
)

const groupOptions = computed(() =>
	props.groupFields.map((field) => ({
		label: field.label,
		onClick: () => {
			groupBy.value = field.fieldname
		},
	})),
)

const sortOptions = computed(() =>
	props.sortFields.flatMap((field) => [
		{
			label: `${field.label} · Ascending`,
			onClick: () => {
				sort.value = `${field.fieldname} asc`
			},
		},
		{
			label: `${field.label} · Descending`,
			onClick: () => {
				sort.value = `${field.fieldname} desc`
			},
		},
	]),
)

function selectOptions(field) {
	if (Array.isArray(field.options)) {
		return [{ label: field.label, value: '' }, ...field.options]
	}
	const lines = String(field.options || '')
		.split('\n')
		.map((line) => line.trim())
		.filter(Boolean)
	return [{ label: field.label, value: '' }, ...lines.map((value) => ({ label: value, value }))]
}

function toggleColumn(key) {
	const current = visible.value || []
	visible.value = current.includes(key)
		? current.filter((item) => item !== key)
		: [...current, key]
}
</script>

<style scoped>
.quick-filters {
	scrollbar-width: none;
}
.quick-filters::-webkit-scrollbar {
	display: none;
}
</style>
