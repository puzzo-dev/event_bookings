import { createRouter, createWebHistory } from 'vue-router'

const routes = [
	{
		path: '/',
		name: 'Dashboard',
		component: () => import('./pages/Dashboard.vue'),
		meta: { title: 'Dashboard' },
	},
	{
		path: '/leads',
		name: 'Leads',
		component: () => import('./pages/Leads.vue'),
		meta: { title: 'Leads' },
	},
	{
		path: '/quotations',
		component: () => import('./pages/Quotations.vue'),
		meta: { title: 'Quotations' },
		children: [
			{ path: '', name: 'Quotations' },
			{
				path: 'new',
				name: 'QuotationNew',
				component: () => import('./pages/QuotationForm.vue'),
			},
		],
	},
	{
		path: '/quotations/:name',
		name: 'QuotationDetail',
		component: () => import('./pages/QuotationForm.vue'),
		meta: { title: 'Quotation', nav: 'Quotations' },
	},
	{
		path: '/bookings',
		component: () => import('./pages/Bookings.vue'),
		meta: { title: 'Bookings' },
		children: [
			{ path: '', name: 'Bookings' },
			{
				path: 'new',
				name: 'BookingNew',
				component: () => import('./pages/BookingForm.vue'),
			},
		],
	},
	{
		path: '/bookings/:name',
		name: 'BookingDetail',
		component: () => import('./pages/BookingForm.vue'),
		meta: { title: 'Booking', nav: 'Bookings' },
	},
	{
		path: '/sales',
		component: () => import('./pages/Sales.vue'),
		meta: { title: 'Sales' },
		children: [
			{ path: '', name: 'Sales' },
			{
				path: 'new',
				name: 'SaleNew',
				component: () => import('./pages/SaleForm.vue'),
			},
		],
	},
	{
		path: '/sales/:name',
		name: 'SaleDetail',
		component: () => import('./pages/SaleForm.vue'),
		meta: { title: 'Sale', nav: 'Sales' },
	},
	{
		path: '/purchases',
		component: () => import('./pages/Purchases.vue'),
		meta: { title: 'Purchases' },
		children: [
			{ path: '', name: 'Purchases' },
			{
				path: 'new',
				name: 'PurchaseNew',
				component: () => import('./pages/PurchaseForm.vue'),
			},
		],
	},
	{
		path: '/purchases/:name',
		name: 'PurchaseDetail',
		component: () => import('./pages/PurchaseForm.vue'),
		meta: { title: 'Purchase', nav: 'Purchases' },
	},
	{
		path: '/reviews',
		name: 'Reviews',
		component: () => import('./pages/Reviews.vue'),
		meta: { title: 'Reviews' },
	},
]

const router = createRouter({
	history: createWebHistory('/events-portal'),
	routes,
})

export default router
