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
		name: 'Quotations',
		component: () => import('./pages/Quotations.vue'),
		meta: { title: 'Quotations' },
	},
	{
		path: '/quotations/new',
		name: 'QuotationNew',
		component: () => import('./pages/QuotationForm.vue'),
		meta: { title: 'New Quotation' },
	},
	{
		path: '/quotations/:name',
		name: 'QuotationDetail',
		component: () => import('./pages/QuotationForm.vue'),
		meta: { title: 'Quotation' },
	},
	{
		path: '/bookings',
		name: 'Bookings',
		component: () => import('./pages/Bookings.vue'),
		meta: { title: 'Bookings' },
	},
	{
		path: '/bookings/new',
		name: 'BookingNew',
		component: () => import('./pages/BookingForm.vue'),
		meta: { title: 'New Booking' },
	},
	{
		path: '/bookings/:name',
		name: 'BookingDetail',
		component: () => import('./pages/BookingForm.vue'),
		meta: { title: 'Booking' },
	},
	{
		path: '/sales',
		name: 'Sales',
		component: () => import('./pages/Sales.vue'),
		meta: { title: 'Sales' },
	},
	{
		path: '/sales/new',
		name: 'SaleNew',
		component: () => import('./pages/SaleForm.vue'),
		meta: { title: 'New Sale' },
	},
	{
		path: '/sales/:name',
		name: 'SaleDetail',
		component: () => import('./pages/SaleForm.vue'),
		meta: { title: 'Sale' },
	},
	{
		path: '/purchases',
		name: 'Purchases',
		component: () => import('./pages/Purchases.vue'),
		meta: { title: 'Purchases' },
	},
	{
		path: '/purchases/new',
		name: 'PurchaseNew',
		component: () => import('./pages/PurchaseForm.vue'),
		meta: { title: 'New Purchase' },
	},
	{
		path: '/purchases/:name',
		name: 'PurchaseDetail',
		component: () => import('./pages/PurchaseForm.vue'),
		meta: { title: 'Purchase' },
	},
	{
		path: '/customers',
		name: 'Customers',
		component: () => import('./pages/Placeholder.vue'),
		meta: { title: 'Customers', placeholder: 'Customer directory lands with Phase 2.' },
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
