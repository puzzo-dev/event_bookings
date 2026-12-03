<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageHeader>
			<template #left>
				<Breadcrumbs :items="crumbs" />
			</template>
			<template #right>
				<slot name="actions" />
			</template>
		</PageHeader>

		<div
			v-if="error"
			class="mx-5 mt-4 rounded-lg border border-outline-red-1 bg-surface-red-1 px-4 py-3 text-sm text-ink-red-4"
		>
			{{ error }}
		</div>

		<div v-else class="flex min-h-0 flex-1 overflow-hidden">
			<aside
				class="flex w-80 shrink-0 flex-col overflow-auto border-r border-outline-gray-1 bg-surface-gray-1"
			>
				<div class="flex flex-col gap-2 border-b border-outline-gray-1 px-5 py-5">
					<h2 class="text-2xl font-medium leading-tight text-ink-gray-9">
						{{ title || '—' }}
					</h2>
					<p v-if="subtitle" class="truncate text-sm text-ink-gray-6">{{ subtitle }}</p>
					<div v-if="status">
						<Badge :label="status" variant="subtle" :theme="statusTheme" />
					</div>
				</div>
				<dl>
					<div
						v-for="fact in facts"
						:key="fact.label"
						class="flex flex-col gap-0.5 border-b border-outline-gray-1 px-5 py-3"
					>
						<dt class="text-xs text-ink-gray-5">{{ fact.label }}</dt>
						<dd class="text-sm text-ink-gray-9">
							<router-link v-if="fact.to && fact.value" :to="fact.to" class="hover:underline">
								{{ fact.value }}
							</router-link>
							<a
								v-else-if="fact.href && fact.value"
								:href="fact.href"
								class="hover:underline"
								target="_blank"
								rel="noopener"
							>
								{{ fact.value }}
							</a>
							<span v-else>{{ fact.value || '—' }}</span>
						</dd>
					</div>
				</dl>
			</aside>
			<div class="min-w-0 flex-1 overflow-auto px-6 py-5">
				<slot />
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { Badge, Breadcrumbs } from 'frappe-ui'
import PageHeader from '@/components/PageHeader.vue'

const props = defineProps({
	crumbs: { type: Array, default: () => [] },
	title: { type: String, default: '' },
	subtitle: { type: String, default: '' },
	status: { type: String, default: '' },
	facts: { type: Array, default: () => [] },
	error: { type: String, default: '' },
})

const statusTheme = computed(() => {
	const value = (props.status || '').toLowerCase()
	if (['completed', 'approved', 'paid', 'closed', 'delivered'].includes(value)) return 'green'
	if (['cancelled', 'canceled', 'rejected', 'lost', 'overdue'].includes(value)) return 'red'
	if (['draft', 'open'].includes(value)) return 'gray'
	if (value.includes('hold') || value.includes('partial')) return 'orange'
	return 'blue'
})
</script>
