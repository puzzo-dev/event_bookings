<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageHeader>
			<template #left>
				<ViewTitle title="Dashboard" :show-view="false" />
			</template>
			<template #right>
				<div class="flex flex-wrap items-center gap-2">
				<FormControl
					v-if="companyStore.hasMultipleCompanies"
					class="min-w-56"
					type="select"
					label="Company"
					:model-value="companyStore.company || ''"
					:options="companyOptions"
					:disabled="companyStore.loading || dashboard.loading"
					@update:model-value="onCompanyChange"
				/>
				<template v-if="canEdit && editing">
					<Dropdown :options="addOptions">
						<Button label="Chart" icon-left="plus" />
					</Dropdown>
					<Button label="Reset to Default" icon-left="rotate-ccw" @click="resetDashboard" />
					<Button label="Cancel" @click="cancelEdit" />
					<Button variant="solid" label="Save" :loading="layoutSaving" @click="saveDashboard" />
				</template>
				<template v-else>
					<Button
						v-if="dashboard.data"
						variant="subtle"
						label="Refresh"
						:loading="dashboard.loading"
						@click="reloadDashboard()"
					/>
					<Button
						v-if="canEdit && dashboard.data"
						variant="ghost"
						icon="edit-2"
						@click="startEdit"
					/>
				</template>
				</div>
			</template>
		</PageHeader>

		<div
			v-if="dashboard.error"
			class="mx-5 mt-4 rounded-lg border border-outline-red-1 bg-surface-red-1 px-4 py-3 text-sm text-ink-red-4"
		>
			{{ dashboard.error }}
		</div>

		<div
			v-if="(dashboard.loading || companyStore.loading) && !dashboard.data"
			class="px-5 pt-4 text-sm text-ink-gray-5"
		>
			Loading dashboard…
		</div>

		<template v-if="dashboard.data">
			<GridLayout
				class="h-fit w-full px-3"
				:class="editing ? 'mb-40 select-none' : ''"
				:cols="20"
				:row-height="42"
				:disabled="!editing"
				:model-value="gridLayouts"
				@update:model-value="onGridLayout"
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
							<Tooltip
								v-if="gridItems[index]?.type === 'number_chart' && cardConfig(gridItems[index])"
								class="h-full w-full"
								:text="cardConfig(gridItems[index]).tooltip"
							>
								<NumberChart
									class="h-full min-h-[114px] w-full rounded-md shadow"
									:config="cardConfig(gridItems[index])"
								/>
							</Tooltip>
							<div
								v-else-if="gridItems[index]?.type === 'spacer'"
								class="flex h-full w-full items-center justify-center rounded text-ink-gray-5"
								:class="editing ? 'border border-dashed border-outline-gray-2' : ''"
							>
								{{ editing ? 'Spacer' : '' }}
							</div>
							<div
								v-else
								class="relative h-full w-full overflow-hidden rounded-md bg-surface-base shadow"
							>
								<AxisChart
									v-if="chartView(gridItems[index])?.kind === 'axis' && !chartView(gridItems[index])?.empty"
									:config="chartView(gridItems[index]).config"
								/>
								<DonutChart
									v-else-if="chartView(gridItems[index])?.kind === 'donut' && !chartView(gridItems[index])?.empty"
									:config="chartView(gridItems[index]).config"
								/>
								<FunnelChart
									v-else-if="chartView(gridItems[index])?.kind === 'funnel' && !chartView(gridItems[index])?.empty"
									:config="chartView(gridItems[index]).config"
								/>
								<div
									v-if="chartView(gridItems[index])?.empty"
									class="flex h-full flex-col items-center justify-center px-6 text-center"
									:style="{
										backgroundImage:
											'radial-gradient(ellipse at center, var(--surface-base) 10%, color-mix(in srgb, var(--surface-base) 90%, transparent) 25%, transparent 70%)',
									}"
								>
									<div class="text-base font-medium text-ink-gray-8">
										{{ chartView(gridItems[index]).title }}
									</div>
									<div class="mt-1 text-p-sm text-ink-gray-6">Nothing here yet.</div>
								</div>
							</div>
						</div>
						<button
							v-if="editing"
							type="button"
							class="absolute end-0 top-0 rounded bg-surface-gray-9 p-1 text-ink-white opacity-0 group-hover:opacity-100"
							@click="editingItems.splice(index, 1)"
						>
							<span class="lucide-trash-2 size-3" aria-hidden="true" />
						</button>
					</div>
				</template>
			</GridLayout>
		</template>
	</div>
</template>

<script setup>
import PageHeader from '@/components/PageHeader.vue'
import ViewTitle from '@/components/ViewTitle.vue'
import { computed, onMounted, ref, watch } from 'vue'
import {
	AxisChart,
	Button,
	Dropdown,
	FormControl,
	GridLayout,
	call,
	createResource,
	DonutChart,
	FunnelChart,
	NumberChart,
	Tooltip,
} from 'frappe-ui'
import { useCompanyStore } from '@/stores/company'
import { sessionStore } from '@/stores/session'
import { notifyError, notifySuccess } from '@/utils/notify'

const companyStore = useCompanyStore()
const session = sessionStore()
const canEdit = computed(() =>
	session.roles.some((role) => ['System Manager', 'Event Manager'].includes(role)),
)
const editing = ref(false)
const layoutSaving = ref(false)
const editingItems = ref([])
const companyOptions = computed(() =>
	(companyStore.companies || []).map((c) => ({
		label: `${c.name} (${c.default_currency})`,
		value: c.name,
	})),
)

const dashboard = createResource({
	url: 'event_bookings.portal.api.get_dashboard',
	auto: false,
	makeParams() {
		return { company: companyStore.company || undefined }
	},
	transform(data) {
		if (data?.company) {
			companyStore.company = data.company
			companyStore.currency = data.currency
			if (data.companies?.length) {
				companyStore.companies = data.companies
			}
		}
		return data || { cards: [], charts: [], company: null, currency: null }
	},
	onError(err) {
		console.error(err)
	},
})

const currency = computed(
	() => dashboard.data?.currency || companyStore.currency || null,
)

const allCards = computed(() => dashboard.data?.catalog?.cards || dashboard.data?.cards || [])
const allCharts = computed(() => dashboard.data?.catalog?.charts || dashboard.data?.charts || [])

function placedItems(names, pool, typeFor, w, h, yStart) {
	return names
		.map((name) => pool.find((row) => row.name === name))
		.filter(Boolean)
		.map((row, index) => ({
			id: row.name,
			type: typeFor(row),
			name: row.name,
			layout: {
				i: row.name,
				x: typeFor(row) === 'number_chart' ? (index % 5) * 4 : (index % 2) * 10,
				y: yStart + (typeFor(row) === 'number_chart' ? Math.floor(index / 5) * 2 : Math.floor(index / 2) * 8),
				w,
				h,
			},
		}))
}

function defaultItems() {
	const cards = placedItems(allCards.value.map((card) => card.name), allCards.value, () => 'number_chart', 4, 3, 0)
	const y0 = cards.reduce((max, item) => Math.max(max, item.layout.y + item.layout.h), 0)
	const charts = placedItems(
		allCharts.value.map((chart) => chart.name),
		allCharts.value,
		chartType,
		10,
		8,
		y0,
	)
	return [...cards, ...charts]
}

function chartType(chart) {
	const kind = toChartConfig(chart)?.kind
	if (kind === 'donut') return 'donut_chart'
	if (kind === 'funnel') return 'funnel_chart'
	return 'axis_chart'
}

const sourceItems = computed(() => {
	const saved = dashboard.data?.layout
	if (saved?.items?.length) {
		return saved.items.map((item) => ({
			id: item.id,
			type: item.type,
			name: item.name,
			layout: {
				i: item.layout?.i || item.id,
				x: Number(item.layout?.x) || 0,
				y: Number(item.layout?.y) || 0,
				w: Number(item.layout?.w) || 4,
				h: Number(item.layout?.h) || 3,
			},
		}))
	}
	if (saved?.cards || saved?.charts) {
		const cards = placedItems(saved.cards || [], allCards.value, () => 'number_chart', 4, 3, 0)
		const y0 = cards.reduce((max, item) => Math.max(max, item.layout.y + item.layout.h), 0)
		return [...cards, ...placedItems(saved.charts || [], allCharts.value, chartType, 10, 8, y0)]
	}
	return defaultItems()
})

const gridItems = computed(() => (editing.value ? editingItems.value : sourceItems.value))
const gridLayouts = computed(() => gridItems.value.map((item) => item.layout))

const addOptions = computed(() => {
	const usedCards = new Set(
		editingItems.value.filter((item) => item.type === 'number_chart').map((item) => item.name),
	)
	const usedCharts = new Set(
		editingItems.value
			.filter((item) => item.type !== 'number_chart' && item.type !== 'spacer')
			.map((item) => item.name),
	)
	return [
		...allCards.value
			.filter((card) => !usedCards.has(card.name))
			.map((card) => ({
				label: card.label,
				onClick: () => addGridItem('number_chart', card.name, 4, 3),
			})),
		...allCharts.value
			.filter((chart) => !usedCharts.has(chart.name))
			.map((chart) => ({
				label: chart.label,
				onClick: () => addGridItem(chartType(chart), chart.name, 10, 8),
			})),
		{ label: 'Spacer', onClick: () => addGridItem('spacer', '', 4, 3) },
	]
})

function cardConfig(item) {
	const card = allCards.value.find((row) => row.name === item?.name)
	if (!card) return null
	return toNumberConfig(card, currency.value)
}

function chartView(item) {
	const chart = allCharts.value.find((row) => row.name === item?.name)
	return chart ? toChartConfig(chart) : null
}

function onGridLayout(next) {
	editingItems.value.forEach((item, index) => {
		if (next[index]) item.layout = { ...item.layout, ...next[index] }
	})
}

function addGridItem(type, name, w, h) {
	const y = editingItems.value.reduce((max, item) => Math.max(max, item.layout.y + item.layout.h), 0)
	const id = name || `spacer_${Date.now()}`
	editingItems.value.push({
		id,
		type,
		name,
		layout: { i: id, x: 0, y, w, h },
	})
}

function startEdit() {
	editingItems.value = JSON.parse(JSON.stringify(sourceItems.value))
	editing.value = true
}

function cancelEdit() {
	editing.value = false
}

async function saveDashboard() {
	layoutSaving.value = true
	try {
		await call('event_bookings.portal.form_layout.save_dashboard_layout', {
			items: editingItems.value.map((item) => ({
				id: item.id,
				type: item.type,
				name: item.name,
				layout: item.layout,
			})),
		})
		editing.value = false
		await dashboard.fetch()
		notifySuccess('Dashboard saved')
	} catch (e) {
		notifyError(e, 'Could not save the dashboard')
	} finally {
		layoutSaving.value = false
	}
}

async function resetDashboard() {
	layoutSaving.value = true
	try {
		await call('event_bookings.portal.form_layout.reset_dashboard_layout')
		editing.value = false
		await dashboard.fetch()
		notifySuccess('Dashboard reset')
	} catch (e) {
		notifyError(e, 'Could not reset the dashboard')
	} finally {
		layoutSaving.value = false
	}
}

function reloadDashboard() {
	if (!companyStore.company && !companyStore.companies.length) {
		return
	}
	dashboard.fetch()
}

async function onCompanyChange(next) {
	await companyStore.setCompany(next)
	reloadDashboard()
}

function toNumberConfig(card, currencyCode) {
	const isCurrency = card.format === 'currency'
	const tooltipParts = [card.label]
	if (card.detail?.revenue != null) {
		tooltipParts.push(
			`Revenue ${formatMoney(card.detail.revenue, currencyCode)}`,
			`COGS ${formatMoney(card.detail.cogs, currencyCode)}`,
			`Damages ${formatMoney(card.detail.damages, currencyCode)}`,
		)
	} else if (card.detail?.in_credit) {
		tooltipParts.push('Company is in credit with the tax authority')
	} else if (card.detail?.note) {
		tooltipParts.push(card.detail.note)
	} else if (card.detail?.account) {
		tooltipParts.push(`Account: ${card.detail.account}`)
	}

	return {
		title: card.label,
		value: Number(card.value) || 0,
		// Only show a currency suffix when the company actually has one.
		suffix: isCurrency && currencyCode ? ` ${currencyCode}` : undefined,
		tooltip: tooltipParts.join(' · '),
	}
}

function toChartConfig(chart) {
	const labels = chart.data?.labels || []
	const datasets = chart.data?.datasets || []
	const type = (chart.type || 'line').toLowerCase()

	if (type === 'donut' || type === 'pie') {
		const values = datasets[0]?.values || []
		const rows = labels.map((label, i) => ({
			category: label || 'Unknown',
			value: Number(values[i]) || 0,
		}))
		if (!rows.length) {
			return { key: chart.name, kind: 'donut', empty: true, title: chart.label, config: null }
		}
		return {
			key: chart.name,
			kind: 'donut',
			config: {
				title: chart.label,
				data: rows,
				categoryColumn: 'category',
				valueColumn: 'value',
				colors: chart.colors?.filter(Boolean),
				maxSliceCount: chart.options?.maxSlices || 8,
			},
		}
	}

	if (
		chart.name === 'Event Lead Conversion Funnel' &&
		datasets.length >= 2 &&
		labels.length
	) {
		const funnelRows = datasets.map((ds) => ({
			stage: ds.name || 'Stage',
			value: (ds.values || []).reduce((sum, v) => sum + (Number(v) || 0), 0),
		}))
		if (!funnelRows.some((r) => r.value > 0)) {
			return { key: chart.name, kind: 'funnel', empty: true, title: chart.label, config: null }
		}
		return {
				key: chart.name,
				kind: 'funnel',
				empty: false,
				config: {
					title: chart.label,
					data: funnelRows,
					categoryColumn: 'stage',
					valueColumn: 'value',
					showPercentages: true,
			},
		}
	}

	if (!labels.length || !datasets.length) {
		return { key: chart.name, kind: 'axis', empty: true, title: chart.label, config: null }
	}

	const seriesType =
		type === 'bar' ? 'bar' : type === 'area' ? 'area' : 'line'
	const data = labels.map((label, i) => {
		const row = { period: label }
		for (const ds of datasets) {
			const key = seriesKey(ds.name)
			row[key] = Number(ds.values?.[i]) || 0
		}
		return row
	})

	const empty = data.every((row) =>
		datasets.every((ds) => !Number(row[seriesKey(ds.name)])),
	)
	return {
		key: chart.name,
		kind: 'axis',
		empty,
		title: chart.label,
		config: {
			title: chart.label,
			data,
			colors: chart.colors?.filter(Boolean),
			xAxis: {
				key: 'period',
				type: 'category',
				title: 'Period',
			},
			yAxis: {
				title: '',
			},
			series: datasets.map((ds) => ({
				name: seriesKey(ds.name),
				type: seriesType,
				showDataPoints: seriesType === 'line',
			})),
		},
	}
}

function seriesKey(name) {
	return (
		String(name || 'value')
			.replace(/[^a-zA-Z0-9]+/g, '_')
			.replace(/^_|_$/g, '') || 'value'
	)
}

function formatMoney(value, currencyCode) {
	const amount = Number(value) || 0
	if (!currencyCode) {
		return amount.toLocaleString()
	}
	try {
		return new Intl.NumberFormat(undefined, {
			style: 'currency',
			currency: currencyCode,
			maximumFractionDigits: 0,
		}).format(amount)
	} catch {
		return `${currencyCode} ${amount.toLocaleString()}`
	}
}

onMounted(async () => {
	if (!companyStore.companies.length) {
		await companyStore.refresh()
	}
	reloadDashboard()
})

watch(
	() => companyStore.company,
	(company, prev) => {
		if (company && company !== prev && dashboard.data) {
			// Already handled by onCompanyChange for the select; ignore boot noise.
		}
	},
)
</script>
