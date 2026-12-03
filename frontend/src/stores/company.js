import { defineStore } from 'pinia'
import { call } from 'frappe-ui'

function bootCompany() {
	return (
		window.company ||
		window.boot?.company ||
		window.sysdefaults?.company ||
		null
	)
}

function bootCurrency() {
	return (
		window.currency ||
		window.boot?.currency ||
		window.sysdefaults?.currency ||
		null
	)
}

function bootCompanies() {
	return window.companies || window.boot?.companies || []
}

/**
 * Working company + *default* currency for the portal shell.
 *
 * Like CRM/Helpdesk on a Desk site: company is the signed-in user's working
 * company (user default → permitted companies). `currency` is only
 * Company.default_currency — documents (Quotation, Sales Invoice, Purchase
 * Invoice, Payment Entry) may override currency and conversion_rate at field
 * level using ERPNext Currency Exchange, same as Desk.
 */
export const useCompanyStore = defineStore('events-portal-company', {
	state: () => ({
		company: bootCompany(),
		currency: bootCurrency(),
		companies: bootCompanies(),
		loading: false,
	}),
	getters: {
		hasMultipleCompanies: (state) => (state.companies || []).length > 1,
		currencyForCompany: (state) => (name) => {
			const row = (state.companies || []).find((c) => c.name === name)
			return row?.default_currency || state.currency || null
		},
	},
	actions: {
		async refresh() {
			this.loading = true
			try {
				const ctx = await call('event_bookings.portal.api.get_companies')
				this.company = ctx.company
				this.currency = ctx.currency
				this.companies = ctx.companies || []
			} finally {
				this.loading = false
			}
		},
		async setCompany(company) {
			if (!company || company === this.company) return
			this.loading = true
			try {
				const ctx = await call(
					'event_bookings.portal.api.set_working_company',
					{ company },
				)
				this.company = ctx.company
				this.currency = ctx.currency
				this.companies = ctx.companies || []
			} finally {
				this.loading = false
			}
		},
	},
})
