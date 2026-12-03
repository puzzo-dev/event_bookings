<template>
	<div class="relative flex h-full bg-surface-gray-1">
		<Sidebar
			v-model:collapsed="collapsed"
			class="border-r border-outline-gray-1"
		>
			<div class="flex h-full flex-col p-2">
				<UserDropdown :is-collapsed="collapsed" />

				<div class="-mx-2 mt-2 flex flex-1 flex-col gap-0.5 overflow-y-auto px-2">
					<nav class="flex flex-col gap-0.5">
						<SidebarItem
							v-for="item in visibleItems"
							:key="item.key"
							:label="item.label"
							:to="item.to"
							:active="isActive(item)"
							@click="selectItem(item)"
						>
							<template #prefix>
								<span
									class="relative grid size-4 shrink-0 place-items-center text-ink-gray-7"
								>
									<component :is="item.icon" class="size-4" />
								</span>
							</template>
						</SidebarItem>
					</nav>
				</div>

				<div class="mt-auto flex flex-col gap-1 pt-2">
					<SidebarItem
						:label="collapsed ? 'Expand' : 'Collapse'"
						@click="collapsed = !collapsed"
					>
						<template #prefix>
							<CollapseSidebar
								class="size-4 text-ink-gray-7 duration-300 ease-in-out"
								:class="{ '[transform:rotateY(180deg)]': collapsed }"
							/>
						</template>
					</SidebarItem>
				</div>
			</div>
		</Sidebar>
	</div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Sidebar, SidebarItem } from 'frappe-ui'
import LucideLayoutDashboard from '~icons/lucide/layout-dashboard'
import LucideUserPlus from '~icons/lucide/user-plus'
import LucideFileText from '~icons/lucide/file-text'
import LucideCalendar from '~icons/lucide/calendar'
import LucideBanknote from '~icons/lucide/banknote'
import LucidePackage from '~icons/lucide/package'
import LucideUsers from '~icons/lucide/users'
import LucideStar from '~icons/lucide/star'
import UserDropdown from '@/components/UserDropdown.vue'
import CollapseSidebar from '@/components/Icons/CollapseSidebar.vue'
import { sessionStore } from '@/stores/session'
import { useSidebarStore } from '@/stores/sidebar'

const session = sessionStore()
const sidebarStore = useSidebarStore()
const route = useRoute()
const router = useRouter()

const collapsed = computed({
	get: () => !sidebarStore.isExpanded,
	set: (value) => sidebarStore.toggleExpanded(!value),
})

const navItems = [
	{
		key: 'Dashboard',
		label: 'Dashboard',
		to: { name: 'Dashboard' },
		icon: LucideLayoutDashboard,
		roles: null,
	},
	{
		key: 'Leads',
		label: 'Leads',
		to: { name: 'Leads' },
		icon: LucideUserPlus,
		roles: [
			'System Manager',
			'Event Manager',
			'Sales Manager',
			'Sales User',
		],
	},
	{
		key: 'Quotations',
		label: 'Quotations',
		to: { name: 'Quotations' },
		icon: LucideFileText,
		roles: ['System Manager', 'Event Manager', 'Sales Manager', 'Sales User'],
		match: ['Quotations', 'QuotationNew', 'QuotationDetail'],
	},
	{
		key: 'Bookings',
		label: 'Bookings',
		to: { name: 'Bookings' },
		icon: LucideCalendar,
		roles: null,
		match: ['Bookings', 'BookingNew', 'BookingDetail'],
	},
	{
		key: 'Sales',
		label: 'Sales',
		to: { name: 'Sales' },
		icon: LucideBanknote,
		roles: [
			'System Manager',
			'Event Manager',
			'Sales Manager',
			'Sales User',
			'Accounts User',
		],
		match: ['Sales', 'SaleNew', 'SaleDetail'],
	},
	{
		key: 'Purchases',
		label: 'Purchases',
		to: { name: 'Purchases' },
		icon: LucidePackage,
		roles: ['System Manager', 'Event Manager', 'Accounts User'],
		match: ['Purchases', 'PurchaseNew', 'PurchaseDetail'],
	},
	{
		key: 'Customers',
		label: 'Customers',
		to: { name: 'Customers' },
		icon: LucideUsers,
		roles: [
			'System Manager',
			'Event Manager',
			'Sales Manager',
			'Sales User',
			'Accounts User',
		],
	},
	{
		key: 'Reviews',
		label: 'Reviews',
		to: { name: 'Reviews' },
		icon: LucideStar,
		roles: ['System Manager', 'Event Manager', 'Event Assistant'],
	},
]

const visibleItems = computed(() =>
	navItems.filter(
		(item) =>
			!item.roles || item.roles.some((role) => session.roles.includes(role)),
	),
)

const activeKey = ref(currentKey())

function currentKey() {
	const name = route.name
	for (const item of navItems) {
		if (item.match?.includes(name) || item.key === name) {
			return item.key
		}
	}
	return name || 'Dashboard'
}

function isActive(item) {
	return activeKey.value === item.key
}

function selectItem(item) {
	activeKey.value = item.key
	if (route.name !== item.to.name) {
		router.push(item.to)
	}
}

watch(
	() => route.name,
	() => {
		activeKey.value = currentKey()
	},
)
</script>
