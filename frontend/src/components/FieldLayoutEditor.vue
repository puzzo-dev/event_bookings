<template>
	<div class="flex flex-col gap-5">
		<div
			class="flex max-w-full items-center justify-between gap-2 overflow-x-auto rounded bg-surface-gray-2 px-2.5 py-2 text-base"
		>
			<div v-if="showTabLabels" class="flex items-center gap-2 overflow-auto py-1">
				<button
					v-for="(tab, index) in tabs"
					:key="tab.name"
					type="button"
					class="flex shrink-0 cursor-pointer items-center gap-2 rounded"
					:class="
						tabIndex === index
							? 'bg-surface-base text-ink-gray-9 shadow-sm'
							: 'text-ink-gray-5 hover:bg-surface-base hover:text-ink-gray-9 hover:shadow-sm'
					"
					@click="tabIndex = index"
				>
					<div class="px-2 py-1" @dblclick.stop="tab.editingLabel = true">
						<span v-if="!tab.editingLabel">{{ tab.label || 'Untitled' }}</span>
						<span v-else class="flex items-center gap-1" @click.stop>
							<Input
								v-model="tab.label"
								@keydown.enter="tab.editingLabel = false"
								@blur="tab.editingLabel = false"
							/>
							<Button variant="ghost" icon="check" @click="tab.editingLabel = false" />
						</span>
					</div>
				</button>
			</div>
			<Button
				variant="ghost"
				class="!h-6.5 !text-ink-gray-5 hover:!text-ink-gray-9"
				:class="showTabLabels ? '' : 'w-full justify-start'"
				label="Add Tab"
				icon-left="plus"
				@click="addTab"
			/>
		</div>

		<div v-if="currentTab" class="min-h-[34rem]">
			<div class="flex flex-col gap-5">
				<div
					v-for="(section, sectionIndex) in currentTab.sections"
					:key="section.name"
					class="flex flex-col gap-1.5 rounded bg-surface-gray-2 p-2.5"
				>
					<div class="flex items-center justify-between">
						<div class="flex h-7 max-w-fit items-center gap-2 text-base-medium leading-4 text-ink-gray-9">
							<svg class="h-3.5 shrink-0 cursor-grab text-ink-gray-3" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path fill-rule="evenodd" d="M9.25 13a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM9.25 3a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM9.25 8a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM4.25 13a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM4.25 3a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM4.25 8a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0Z" fill="currentColor"/></svg>
							<div class="cursor-pointer" @dblclick="section.editingLabel = true">
								<div
									v-if="!section.editingLabel"
									class="flex items-center gap-2"
									:class="{
										italic: !section.label,
										'text-ink-gray-3': !section.label || section.hideLabel,
									}"
								>
									{{ section.hideLabel || !section.label ? 'No Label' : section.label }}
								</div>
								<div v-else class="flex items-center gap-2" @click.stop>
									<Input
										v-model="section.label"
										@keydown.enter="section.editingLabel = false"
										@blur="section.editingLabel = false"
									/>
									<Button variant="ghost" icon="check" @click="section.editingLabel = false" />
								</div>
							</div>
						</div>
						<div class="flex items-center gap-1.5">
							<span
								v-if="fieldCount(section)"
								class="rounded bg-surface-gray-3 px-1.5 py-0.5 text-xs leading-none text-ink-gray-4"
							>
								{{ fieldCount(section) }}
								{{ fieldCount(section) === 1 ? 'field' : 'fields' }}
							</span>
							<Dropdown :options="sectionOptions(section, sectionIndex)">
								<Button variant="ghost">
									<span class="lucide-more-horizontal h-4" aria-hidden="true" />
								</Button>
							</Dropdown>
						</div>
					</div>
					<div class="flex gap-2">
						<div
							v-for="column in section.columns"
							:key="column.name"
							class="flex flex-1 cursor-grab flex-col gap-1.5 rounded border border-dashed border-outline-gray-2 bg-surface-elevation-2 p-2"
							@dragover.prevent
							@drop="onDrop(column)"
						>
							<div
								v-for="field in column.fields"
								:key="field.fieldname"
								draggable="true"
								class="flex cursor-auto items-center justify-between gap-2 rounded border border-outline-gray-2 bg-surface-elevation-2 px-2.5 py-2 text-base leading-4 text-ink-gray-8"
								@dragstart="onDragStart(column, field)"
							>
								<div class="flex min-w-0 items-center gap-2 truncate">
									<svg class="h-3.5 shrink-0 cursor-grab" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path fill-rule="evenodd" d="M9.25 13a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM9.25 3a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM9.25 8a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM4.25 13a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM4.25 3a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0ZM4.25 8a1.25 1.25 0 1 0 2.5 0 1.25 1.25 0 0 0-2.5 0Z" fill="currentColor"/></svg>
									<div class="truncate">{{ field.label }}</div>
								</div>
								<Button
									variant="ghost"
									class="!size-4 rounded-sm"
									icon="x"
									@click="removeField(column, field)"
								/>
							</div>
							<Combobox
								:model-value="null"
								:options="availableFields"
								@update:selected-option="(option) => addField(column, option)"
							>
								<template #trigger="{ open, setOpen }">
									<Button
										class="w-full !h-8 !bg-surface-elevation-2"
										variant="outline"
										label="Add Field"
										icon-left="plus"
										@click="setOpen(!open)"
									/>
								</template>
								<template #item-label="{ item }">
									<div class="flex flex-col gap-1 text-ink-gray-9">
										<div>{{ item.label }}</div>
										<div class="text-sm text-ink-gray-4">
											{{ item.fieldname }} - {{ item.fieldtype }}
										</div>
									</div>
								</template>
							</Combobox>
						</div>
					</div>
				</div>
			</div>
			<div class="mt-5">
				<Button
					class="h-8 w-full"
					variant="subtle"
					label="Add Section"
					icon-left="plus"
					@click="addSection"
				/>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { Button, Combobox, Dropdown, Input } from 'frappe-ui'

const props = defineProps({
	available: { type: Array, default: () => [] },
})

const tabs = defineModel({ type: Array, default: () => [] })
const tabIndex = ref(0)
const dragField = ref(null)

const currentTab = computed(() => tabs.value[tabIndex.value])
const showTabLabels = computed(() => (tabs.value || []).some((tab) => tab.label))

const placed = computed(() => {
	const names = new Set()
	for (const tab of tabs.value || []) {
		for (const section of tab.sections || []) {
			for (const column of section.columns || []) {
				for (const field of column.fields || []) {
					names.add(field.fieldname)
				}
			}
		}
	}
	return names
})

const availableFields = computed(() =>
	(props.available || [])
		.filter((field) => !placed.value.has(field.fieldname))
		.map((field) => ({
			label: field.label,
			value: field.fieldname,
			fieldname: field.fieldname,
			fieldtype: field.fieldtype,
		})),
)

function rid(prefix) {
	return `${prefix}_${Math.random().toString(36).slice(2, 8)}`
}

function fieldCount(section) {
	return (section.columns || []).reduce((count, column) => count + (column.fields || []).length, 0)
}

function emptyColumns(count = 3) {
	return Array.from({ length: count }, () => ({ name: rid('column'), fields: [] }))
}

function addTab() {
	if (tabs.value.length === 1 && !tabs.value[0].label) {
		tabs.value[0].label = 'New Tab'
		tabs.value[0].editingLabel = true
		return
	}
	tabs.value.push({
		label: 'New Tab',
		name: rid('tab'),
		editingLabel: true,
		sections: [],
	})
	tabIndex.value = tabs.value.length - 1
}

function addSection() {
	if (!currentTab.value) return
	currentTab.value.sections.push({
		label: '',
		name: rid('section'),
		opened: true,
		columns: emptyColumns(3),
	})
}

function addField(column, option) {
	if (!option?.fieldname) return
	if (column.fields.some((field) => field.fieldname === option.fieldname)) return
	const source = props.available.find((field) => field.fieldname === option.fieldname) || option
	column.fields.push({ ...source })
}

function removeField(column, field) {
	column.fields.splice(column.fields.indexOf(field), 1)
}

function onDragStart(column, field) {
	dragField.value = { column, field }
}

function onDrop(column) {
	const payload = dragField.value
	dragField.value = null
	if (!payload || payload.column === column) return
	const index = payload.column.fields.indexOf(payload.field)
	if (index >= 0) payload.column.fields.splice(index, 1)
	column.fields.push(payload.field)
}

function sectionOptions(section, sectionIndex) {
	return [
		{
			label: 'Edit',
			icon: 'edit',
			onClick: () => {
				section.editingLabel = true
			},
		},
		{
			label: 'Add Column',
			icon: 'columns',
			onClick: () => {
				if (section.columns.length >= 4) return
				section.columns.push({ name: rid('column'), fields: [] })
			},
		},
		{
			label: 'Remove Last Column',
			icon: 'trash-2',
			onClick: () => {
				if (section.columns.length > 1) section.columns.pop()
			},
		},
		{
			label: 'Remove Section',
			icon: 'trash-2',
			onClick: () => {
				currentTab.value.sections.splice(sectionIndex, 1)
			},
		},
	]
}
</script>
