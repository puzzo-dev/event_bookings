<template>
	<div class="space-y-6">
		<div class="flex flex-wrap items-end justify-between gap-3">
			<div>
				<h1 class="text-xl font-semibold text-ink-gray-9">Dashboard</h1>
				<p class="mt-1 text-sm text-ink-gray-6">
					{{
						companyStore.company
							? `Working company: ${companyStore.company}`
							: 'Select a company to load KPIs and charts.'
					}}
				</p>
			</div>
			<div class="flex flex-wrap items-center gap-2">
				<select
					v-if="companyStore.hasMultipleCompanies"
					class="rounded-md border border-outline-gray-2 bg-surface-white px-3 py-2 text-sm text-ink-gray-8"
					:value="companyStore.company || ''"
					:disabled="companyStore.loading || dashboard.loading"
					@change="onCompanyChange"
				>
					<option
						v-for="c in companyStore.companies"
						:key="c.name"
						:value="c.name"
					>
						{{ c.name }} ({{ c.default_currency }})
					</option>
				</select>
				<Button
					v-if="dashboard.data"
					variant="subtle"
					:loading="dashboard.loading"
					@click="reloadDashboard()"
				>
					Refresh
				</Button>
			</div>
		</div>

		<div
			v-if="dashboard.error"
			class="rounded-lg border border-outline-red-1 bg-surface-red-1 px-4 py-3 text-sm text-ink-red-4"
		>
			{{ dashboard.error }}
		</div>

		<div
			v-if="(dashboard.loading || companyStore.loading) && !dashboard.data"
			class="text-sm text-ink-gray-5"
		>
			Loading dashboard…
		</div>

		<template v-if="dashboard.data">
			<!-- Number cards — frappe-ui NumberChart (same as CRM / Helpdesk) -->
			<div
				class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
			>
				<Tooltip
					v-for="(card, index) in numberCards"
					:key="card.title + index"
					:text="card.tooltip || card.title"
				>
					<NumberChart
						class="min-h-[114px] rounded-md border border-outline-gray-1"
						:config="card"
					/>
				</Tooltip>
			</div>

			<!-- Charts — frappe-ui AxisChart / DonutChart / FunnelChart -->
			<div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
				<template v-for="chart in chartConfigs" :key="chart.key">
					<div
						v-if="chart.kind === 'axis'"
						class="min-h-80 overflow-hidden rounded-md border border-outline-gray-1 bg-surface-base"
					>
						<AxisChart :config="chart.config" />
					</div>
					<div
						v-else-if="chart.kind === 'donut'"
						class="min-h-80 overflow-hidden rounded-md border border-outline-gray-1 bg-surface-base"
					>
						<DonutChart :config="chart.config" />
					</div>
					<div
						v-else-if="chart.kind === 'funnel'"
						class="min-h-80 overflow-hidden rounded-md border border-outline-gray-1 bg-surface-base"
					>
						<FunnelChart :config="chart.config" />
					</div>
				</template>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed, onMounted, watch } from 'vue'
import {
	AxisChart,
	Button,
	createResource,
	DonutChart,
	FunnelChart,
	NumberChart,
	Tooltip,
} from 'frappe-ui'
import { useCompanyStore } from '@/stores/company'

const companyStore = useCompanyStore()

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

const numberCards = computed(() => {
	const cards = dashboard.data?.cards || []
	return cards.map((card) => toNumberConfig(card, currency.value))
})

const chartConfigs = computed(() => {
	const charts = dashboard.data?.charts || []
	return charts.map(toChartConfig).filter(Boolean)
})

function reloadDashboard() {
	if (!companyStore.company && !companyStore.companies.length) {
		return
	}
	dashboard.fetch()
}

async function onCompanyChange(event) {
	const next = event.target.value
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
		if (!rows.length) return null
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
		if (funnelRows.some((r) => r.value > 0)) {
			return {
				key: chart.name,
				kind: 'funnel',
				config: {
					title: chart.label,
					data: funnelRows,
					categoryColumn: 'stage',
					valueColumn: 'value',
					showPercentages: true,
				},
			}
		}
	}

	if (!labels.length || !datasets.length) return null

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

	return {
		key: chart.name,
		kind: 'axis',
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
