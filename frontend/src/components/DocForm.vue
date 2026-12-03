<template>
	<div v-if="layout" class="space-y-5">
		<div v-if="!hideToolbar && canEdit && !customizing" class="flex justify-end">
			<Button variant="ghost" icon="edit-2" @click="startCustomize" />
		</div>

		<template v-if="customizing && !hideToolbar">
			<div class="flex items-center justify-between gap-2">
				<Button
					:label="preview ? 'Hide Preview' : 'Show Preview'"
					@click="preview = !preview"
				/>
				<div class="flex gap-2">
					<Button label="Reset" @click="resetLayout" />
					<Button variant="solid" label="Save" :loading="layoutSaving" @click="saveLayout" />
				</div>
			</div>
		</template>

		<FieldLayoutEditor
			v-if="customizing && !preview"
			v-model="draftTabs"
			:available="available"
		/>
		<template v-else>
			<section
				v-for="(section, index) in displaySections"
				:key="(section.name || section.label) + index"
				class="flex flex-col gap-4 sm:flex-row"
				:class="section.hideBorder ? '' : 'mt-5 border-t border-outline-gray-2 pt-5'"
			>
				<div
					v-for="column in section.columns"
					:key="column.name"
					class="min-w-0 flex-1 space-y-4"
				>
					<DocField
						v-for="field in column.fields"
						:key="field.fieldname"
						:field="field"
						:model="model"
						:disabled="disabled || (customizing && preview)"
					/>
				</div>
			</section>
			<DocTable
				v-for="table in layout.tables"
				v-show="showTables && !customizing"
				:key="table.fieldname"
				:table="table"
				v-model="model[table.fieldname]"
				:disabled="disabled"
			/>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { Button, call } from 'frappe-ui'
import DocField from './DocField.vue'
import DocTable from './DocTable.vue'
import FieldLayoutEditor from './FieldLayoutEditor.vue'
import { layoutRevision } from '@/composables/formLayout'
import { sessionStore } from '@/stores/session'
import { notifyError, notifySuccess } from '@/utils/notify'

const props = defineProps({
	doctype: { type: String, required: true },
	disabled: { type: Boolean, default: false },
	showTables: { type: Boolean, default: true },
	hideToolbar: { type: Boolean, default: false },
})

const model = defineModel({ type: Object, required: true })
const layout = ref(null)
const session = sessionStore()
const canEdit = computed(() =>
	session.roles.some((role) => ['System Manager', 'Event Manager'].includes(role)),
)
const customizing = ref(false)
const preview = ref(false)
const draftTabs = ref([])
const available = ref([])
const layoutSaving = ref(false)

const displaySections = computed(() => {
	const tabs = customizing.value ? draftTabs.value : layout.value?.tabs || []
	if (tabs.length) {
		return tabs.flatMap((tab) =>
			(tab.sections || [])
				.map((section) => ({
					...section,
					columns: (section.columns || []).filter((column) => column.fields?.length),
				}))
				.filter((section) => section.columns.length),
		)
	}
	return layout.value?.sections || []
})

async function load() {
	layout.value = await call('event_bookings.portal.form_layout.get_form_layout', {
		doctype: props.doctype,
	})
	if (!props.showTables) return
	for (const table of layout.value?.tables || []) {
		if (!Array.isArray(model.value[table.fieldname]) || !model.value[table.fieldname].length) {
			model.value[table.fieldname] = [blankRow(table)]
		}
	}
}

function blankRow(table) {
	const row = {}
	for (const field of table.fields || []) {
		row[field.fieldname] = ''
	}
	if ('qty' in row) row.qty = 1
	return row
}

async function startCustomize() {
	preview.value = false
	available.value = await call('event_bookings.portal.form_layout.get_available_fields', {
		doctype: props.doctype,
	})
	draftTabs.value = JSON.parse(JSON.stringify(layout.value?.tabs || []))
	customizing.value = true
}

function cancelCustomize() {
	customizing.value = false
	preview.value = false
}

function layoutPayload() {
	return draftTabs.value.map((tab) => ({
		label: tab.label || '',
		name: tab.name,
		sections: (tab.sections || []).map((section) => ({
			label: section.label || '',
			name: section.name,
			opened: section.opened !== false,
			hideBorder: !!section.hideBorder,
			hideLabel: !!section.hideLabel,
			collapsible: !!section.collapsible,
			columns: (section.columns || []).map((column) => ({
				name: column.name,
				fields: (column.fields || []).map((field) => field.fieldname),
			})),
		})),
	}))
}

async function saveLayout() {
	layoutSaving.value = true
	try {
		await call('event_bookings.portal.form_layout.save_form_layout', {
			doctype: props.doctype,
			layout: layoutPayload(),
		})
		customizing.value = false
		preview.value = false
		layoutRevision.value += 1
		await load()
		notifySuccess('Form layout saved')
	} catch (e) {
		notifyError(e, 'Could not save this form')
	} finally {
		layoutSaving.value = false
	}
}

async function resetLayout() {
	layoutSaving.value = true
	try {
		const data = await call('event_bookings.portal.form_layout.reset_form_layout', {
			doctype: props.doctype,
		})
		layout.value = data
		draftTabs.value = JSON.parse(JSON.stringify(data?.tabs || []))
		preview.value = false
		layoutRevision.value += 1
		notifySuccess('Form layout reset')
	} catch (e) {
		notifyError(e, 'Could not reset this form')
	} finally {
		layoutSaving.value = false
	}
}

watch(
	() => props.doctype,
	() => load(),
)
watch(layoutRevision, () => {
	if (!customizing.value) load()
})

onMounted(load)

defineExpose({
	layout,
	customizing,
	preview,
	layoutSaving,
	canEdit,
	startCustomize,
	cancelCustomize,
	saveLayout,
	resetLayout,
})
</script>
