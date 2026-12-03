<template>
	<div class="flex items-center">
		<span
			class="px-0.5 py-1 text-lg-medium"
			:class="showView ? 'text-ink-gray-5' : 'text-ink-gray-8'"
		>
			{{ title }}
		</span>
		<template v-if="showView">
			<span class="mx-0.5 text-base text-ink-gray-4" aria-hidden="true">/</span>
			<Dropdown :options="viewOptions">
				<template #default="{ open }">
					<Button
						variant="ghost"
						class="text-lg-medium text-nowrap"
						:label="current.label"
						:icon-right="open ? 'chevron-up' : 'chevron-down'"
					>
						<template #prefix>
							<svg class="h-4 w-4" viewBox="0 0 16 16" fill="none" aria-hidden="true">
								<path
									v-if="current.name === 'list'"
									d="M2.5 4.25h11M2.5 8h11M2.5 11.75h11"
									stroke="currentColor"
									stroke-width="1.4"
									stroke-linecap="round"
								/>
								<path
									v-else-if="current.name === 'group_by'"
									d="M2.5 3.5h4.5v4H2.5zM9 3.5h4.5M9 6h3M2.5 10h11M2.5 12.75h11"
									stroke="currentColor"
									stroke-width="1.4"
									stroke-linecap="round"
									stroke-linejoin="round"
								/>
								<path
									v-else
									d="M3 2.5h2.5v11H3zM6.75 2.5H9.5V8H6.75zM10.5 2.5H13v6h-2.5z"
									stroke="currentColor"
									stroke-width="1.4"
									stroke-linejoin="round"
								/>
							</svg>
						</template>
					</Button>
				</template>
				<template #item-suffix="{ item }">
					<svg
						v-if="item.selected"
						class="size-4 text-ink-gray-7"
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
				</template>
			</Dropdown>
		</template>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Button, Dropdown } from 'frappe-ui'
import { usePortalView } from '@/utils/view'

defineProps({
	title: { type: String, required: true },
	showView: { type: Boolean, default: true },
})

const route = useRoute()
const router = useRouter()
const { view } = usePortalView()

const views = [
	{ name: 'list', label: 'List' },
	{ name: 'group_by', label: 'Group By' },
	{ name: 'kanban', label: 'Kanban' },
]

const current = computed(() => views.find((item) => item.name === view.value) || views[0])

const viewOptions = computed(() => [
	{
		group: 'Standard Views',
		hideLabel: true,
		items: views.map((item) => ({
			label: item.label,
			selected: item.name === view.value,
			onClick: () => setView(item.name),
		})),
	},
])

function setView(name) {
	const query = { ...route.query }
	if (name === 'list') delete query.view
	else query.view = name
	router.replace({ query })
}
</script>
