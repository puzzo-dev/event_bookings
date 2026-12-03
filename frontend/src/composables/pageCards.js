import { computed, ref } from 'vue'
import { call } from 'frappe-ui'
import { notifyError, notifySuccess } from '@/utils/notify'

function defaultLayout(title, index) {
	return {
		i: title,
		x: (index % 5) * 4,
		y: Math.floor(index / 5) * 3,
		w: 4,
		h: 3,
	}
}

function asItems(rows) {
	return (rows || [])
		.map((row, index) => {
			const title = typeof row === 'string' ? row : row?.title
			if (!title) return null
			const layout = typeof row === 'object' && row?.layout ? row.layout : {}
			return {
				title,
				layout: {
					i: title,
					x: Number(layout.x ?? defaultLayout(title, index).x) || 0,
					y: Number(layout.y ?? defaultLayout(title, index).y) || 0,
					w: Number(layout.w) || 4,
					h: Number(layout.h) || 3,
				},
			}
		})
		.filter(Boolean)
}

export function usePageCards(page, allCards) {
	const saved = ref(null)
	const customized = ref(false)
	const editing = ref(false)
	const draft = ref([])
	const saving = ref(false)

	const placed = computed(() => {
		if (customized.value && Array.isArray(saved.value)) return asItems(saved.value)
		return asItems((allCards.value || []).map((card) => card.title))
	})

	const shown = computed(() => (editing.value ? draft.value : placed.value))

	const items = computed(() =>
		shown.value
			.map((item) => {
				const card = (allCards.value || []).find((row) => row.title === item.title)
				if (!card) return null
				return {
					title: item.title,
					value: card.value,
					layout: item.layout,
				}
			})
			.filter(Boolean),
	)

	const addOptions = computed(() =>
		(allCards.value || [])
			.filter((card) => !draft.value.some((item) => item.title === card.title))
			.map((card) => ({
				label: card.title,
				onClick: () => {
					const y = draft.value.reduce(
						(max, item) => Math.max(max, item.layout.y + item.layout.h),
						0,
					)
					draft.value = [
						...draft.value,
						{ title: card.title, layout: { i: card.title, x: 0, y, w: 4, h: 3 } },
					]
				},
			})),
	)

	async function loadLayout() {
		const data = await call('event_bookings.portal.form_layout.get_page_cards', { page })
		customized.value = Boolean(data?.customized)
		saved.value = data?.cards || []
	}

	function startEdit() {
		draft.value = JSON.parse(JSON.stringify(placed.value))
		editing.value = true
	}

	function removeCard(title) {
		draft.value = draft.value.filter((item) => item.title !== title)
	}

	function onLayout(next) {
		draft.value.forEach((item, index) => {
			if (next[index]) item.layout = { ...item.layout, ...next[index], i: item.title }
		})
	}

	function cancelEdit() {
		editing.value = false
	}

	async function saveCards() {
		saving.value = true
		try {
			const data = await call('event_bookings.portal.form_layout.save_page_cards', {
				page,
				cards: draft.value.map((item) => ({ title: item.title, layout: item.layout })),
			})
			customized.value = Boolean(data?.customized)
			saved.value = data?.cards || []
			editing.value = false
			notifySuccess('Cards saved')
		} catch (e) {
			notifyError(e, 'Could not save cards')
		} finally {
			saving.value = false
		}
	}

	async function resetCards() {
		saving.value = true
		try {
			await call('event_bookings.portal.form_layout.reset_page_cards', { page })
			customized.value = false
			saved.value = null
			editing.value = false
			notifySuccess('Cards reset')
		} catch (e) {
			notifyError(e, 'Could not reset cards')
		} finally {
			saving.value = false
		}
	}

	return {
		items,
		editing,
		saving,
		addOptions,
		loadLayout,
		startEdit,
		removeCard,
		onLayout,
		cancelEdit,
		saveCards,
		resetCards,
	}
}
