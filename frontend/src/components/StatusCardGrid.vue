<template>
	<GridLayout
		v-if="items.length"
		class="h-fit w-full px-3"
		:class="editing ? 'mb-10 select-none' : ''"
		:cols="20"
		:row-height="42"
		:disabled="!editing"
		:model-value="layouts"
		@update:model-value="$emit('layout', $event)"
	>
		<template #item="{ index }">
			<div class="group relative flex h-full w-full p-2">
				<div
					class="flex h-full w-full"
					:class="
						editing
							? 'pointer-events-none [&>div:first-child]:rounded [&>div:first-child]:group-hover:ring-2 [&>div:first-child]:group-hover:ring-outline-gray-2'
							: ''
					"
				>
					<NumberChart
						class="h-full min-h-[114px] w-full rounded-md shadow"
						:config="{ title: items[index].title, value: items[index].value, prefix: '' }"
					/>
				</div>
				<button
					v-if="editing"
					type="button"
					class="absolute end-0 top-0 rounded bg-surface-gray-9 p-1 text-ink-white opacity-0 group-hover:opacity-100"
					@click="$emit('remove', items[index].title)"
				>
					<span class="lucide-trash-2 size-3" aria-hidden="true" />
				</button>
			</div>
		</template>
	</GridLayout>
</template>

<script setup>
import { computed } from 'vue'
import { GridLayout, NumberChart } from 'frappe-ui'

const props = defineProps({
	items: { type: Array, default: () => [] },
	editing: { type: Boolean, default: false },
})

defineEmits(['layout', 'remove'])

const layouts = computed(() => props.items.map((item) => item.layout))
</script>
