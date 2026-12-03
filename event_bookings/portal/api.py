# Copyright (c) 2026, I-Varse Technologies NG and contributors
# License: MIT. See license.txt

"""Staff portal whitelisted APIs (mounted at /events-portal)."""

from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, get_first_day, get_last_day, nowdate, today

from event_bookings.api.permission import has_app_permission
from event_bookings.permissions import get_permitted_companies

BOOKING_WRITE_FIELDS = (
	"event_name",
	"customer",
	"event_type",
	"event_date",
	"event_time",
	"event_end_time",
	"guest_count",
	"event_location",
	"special_requirements",
	"company",
	"cost_center",
	"contact_phone",
	"event_planner",
)

NUMBER_CARD_NAMES = [
	"Total Revenue",
	"Events This Month",
	"Upcoming Events",
	"New Inquiries",
	"Leads Booked",
	"Deals Pending",
	"Deals Completed",
	"Deals Lost",
	"Pending Invoices",
]

CHART_NAMES = [
	"Event Booking Count Trends",
	"Event Booking Revenue Trends",
	"Event Revenue Trend by Event Type",
	"Events By Event Type",
	"Monthly Events",
	"Event Inquiry vs Conversion",
	"Event Lead Conversion Funnel",
	"Event Deals Completed",
	"Event Deals Lost",
]


def _require_portal_access():
	if frappe.session.user == "Guest" or not has_app_permission():
		frappe.throw(_("You do not have permission to access Events Management"), frappe.PermissionError)


def list_accessible_companies():
	"""Companies the current user may work in (ERPNext multi-company aware)."""
	allowed = get_permitted_companies()
	filters = {}
	if allowed is not None:
		if not allowed:
			return []
		filters["name"] = ["in", allowed]

	return frappe.get_all(
		"Company",
		filters=filters,
		fields=["name", "default_currency", "abbr"],
		order_by="name asc",
		limit_page_length=0,
	)


def _company(company=None):
	"""Resolve working company from arg → user default → global default.

	Honours Company User Permissions. Never invents a currency or company name.
	"""
	companies = list_accessible_companies()
	names = [c.name for c in companies]

	if company:
		if company not in names:
			frappe.throw(
				_("You do not have permission to work in company {0}.").format(company),
				frappe.PermissionError,
			)
		return company

	preferred = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
		"Global Defaults", "default_company"
	)
	if preferred and preferred in names:
		return preferred
	if len(names) == 1:
		return names[0]
	if preferred and frappe.db.exists("Company", preferred) and get_permitted_companies() is None:
		# Unrestricted user whose preferred company was filtered out somehow.
		return preferred
	return names[0] if names else None


def _currency_for_company(company):
	"""Company.default_currency, then System Settings / Global Defaults currency."""
	if company:
		currency = frappe.get_cached_value("Company", company, "default_currency")
		if currency:
			return currency
	return frappe.db.get_default("currency") or frappe.db.get_single_value(
		"System Settings", "currency"
	)


def get_company_context(company=None):
	"""Working company + *default* currency for the signed-in Desk user.

	Same site model as CRM/Helpdesk: company comes from the user on this Desk.
	``currency`` here is Company.default_currency only — Quotation / Sales /
	Purchase documents may override ``currency`` and ``conversion_rate`` at
	field level, using ERPNext Currency Exchange like Desk.
	"""
	companies = list_accessible_companies()
	working = _company(company)
	return {
		"company": working,
		"currency": _currency_for_company(working),
		"companies": companies,
	}


@frappe.whitelist()
def get_companies():
	"""Return working company context for the portal shell."""
	_require_portal_access()
	return get_company_context()


@frappe.whitelist()
def set_working_company(company):
	"""Persist the user's working company (same as Desk user default)."""
	_require_portal_access()
	company = _company(company)
	if not company:
		frappe.throw(_("No company available for this user."))
	frappe.defaults.set_user_default("Company", company)
	return get_company_context(company)


@frappe.whitelist()
def get_exchange_rate(from_currency, to_currency, transaction_date=None, args=None):
	"""Currency Exchange rate — same helper ERPNext Desk uses on sales/purchase.

	``args``: ``for_selling`` (quotes/sales) or ``for_buying`` (purchases).
	"""
	_require_portal_access()
	if not from_currency or not to_currency:
		frappe.throw(_("From and To currency are required"))
	from erpnext.setup.utils import get_exchange_rate as _erp_get_exchange_rate

	rate = _erp_get_exchange_rate(
		from_currency,
		to_currency,
		transaction_date=transaction_date or today(),
		args=args,
	)
	return {"exchange_rate": flt(rate) if rate is not None else 0.0}


@frappe.whitelist()
def get_dashboard(company=None):
	"""Return KPI cards and chart series for the staff portal dashboard."""
	_require_portal_access()
	ctx = get_company_context(company)
	company = ctx["company"]
	if not company:
		frappe.throw(_("Set a default Company for this user to load the dashboard."))

	from event_bookings.portal.form_layout import get_dashboard_layout

	cards = _get_cards(company)
	charts = _get_charts(company)
	saved = get_dashboard_layout()
	catalog = {"cards": cards, "charts": charts}
	if saved is not None:
		cards = [card for name in saved["cards"] for card in cards if card["name"] == name]
		charts = [chart for name in saved["charts"] for chart in charts if chart["name"] == name]

	return {
		**ctx,
		"cards": cards,
		"charts": charts,
		"catalog": catalog,
		"layout": saved,
		"customized": saved is not None,
	}


def _get_cards(company):
	cards = []
	for name in NUMBER_CARD_NAMES:
		if not frappe.db.exists("Number Card", name):
			continue
		doc = frappe.get_cached_doc("Number Card", name)
		value = _number_card_value(doc, company)
		cards.append(
			{
				"name": name,
				"label": _(doc.label or name),
				"value": flt(value),
				"format": "currency" if doc.function == "Sum" else "number",
			}
		)

	pnl = _profit_and_loss_card(company)
	if pnl:
		cards.append(pnl)

	tax = _tax_obligation_card(company)
	if tax:
		cards.append(tax)

	return cards


def _number_card_value(doc, company):
	from frappe.desk.doctype.number_card.number_card import get_result

	filters = frappe.parse_json(doc.filters_json) or []
	if company and doc.document_type and frappe.get_meta(doc.document_type).has_field("company"):
		# Drop any existing company filter, then pin to working company.
		filters = [f for f in filters if not (isinstance(f, (list, tuple)) and len(f) > 1 and f[1] == "company")]
		filters.append([doc.document_type, "company", "=", company])

	try:
		return get_result(doc.as_dict(), filters)
	except Exception:
		frappe.log_error(title=f"Events portal: number card failed ({doc.name})")
		return 0


def _profit_and_loss_card(company):
	"""Net profit for events this month via the profitability report summary."""
	from event_bookings.event_bookings.report.event_booking_profitability.event_booking_profitability import (
		execute,
	)

	today = nowdate()
	filters = {
		"from_date": get_first_day(today),
		"to_date": get_last_day(today),
	}
	if company:
		filters["company"] = company

	try:
		_columns, data, *_rest = execute(filters)
	except Exception:
		frappe.log_error(title="Events portal: profitability card failed")
		return None

	revenue = sum(flt(row.get("total_actual") or row.get("total_estimated")) for row in data)
	cogs = sum(flt(row.get("cogs")) for row in data)
	damages = sum(flt(row.get("damages_cost")) for row in data)
	net_profit = sum(flt(row.get("net_profit")) for row in data)

	return {
		"name": "Profit and Loss",
		"label": _("Profit and Loss"),
		"value": net_profit,
		"format": "currency",
		"detail": {
			"revenue": revenue,
			"cogs": cogs,
			"damages": damages,
			"net_profit": net_profit,
		},
	}


def _tax_obligation_card(company):
	"""Outstanding VAT credit balance on the tax profile account."""
	if not company:
		return {
			"name": "Tax Obligation",
			"label": _("Tax Obligation"),
			"value": 0,
			"format": "currency",
			"detail": {"note": _("Select a company to see tax obligation.")},
		}

	account = _vat_account_for_company(company)
	if not account:
		return {
			"name": "Tax Obligation",
			"label": _("Tax Obligation"),
			"value": 0,
			"format": "currency",
			"detail": {
				"note": _("No tax profile / VAT account found. Set a tax profile in Settings."),
				"in_credit": False,
			},
		}

	from erpnext.accounts.utils import get_balance_on

	# Liability accounts: credit balance = amount still to remit.
	balance = flt(get_balance_on(account, date=nowdate(), company=company))
	# get_balance_on returns signed balance (debit positive for assets).
	# For liabilities, a credit balance is negative in that convention.
	obligation = -balance
	in_credit = obligation < 0

	return {
		"name": "Tax Obligation",
		"label": _("Tax Obligation"),
		"value": abs(obligation),
		"format": "currency",
		"detail": {
			"account": account,
			"in_credit": in_credit,
			"raw_balance": balance,
		},
	}


def _vat_account_for_company(company):
	"""Resolve VAT account from Settings tax profile, else company default template."""
	template = _default_tax_template(company)
	if not template:
		return None

	return frappe.db.get_value(
		"Sales Taxes and Charges",
		{"parent": template, "parenttype": "Sales Taxes and Charges Template"},
		"account_head",
		order_by="idx asc",
	)


def _get_charts(company):
	charts = []
	for name in CHART_NAMES:
		if not frappe.db.exists("Dashboard Chart", name):
			continue
		try:
			payload = _chart_payload(name, company)
			if payload:
				charts.append(payload)
		except Exception:
			frappe.log_error(title=f"Events portal: chart failed ({name})")
	return charts


def _chart_payload(name, company):
	doc = frappe.get_cached_doc("Dashboard Chart", name)
	custom_options = {}
	if doc.custom_options:
		try:
			custom_options = json.loads(doc.custom_options)
		except (TypeError, ValueError):
			custom_options = {}

	try:
		if doc.chart_type == "Report" and doc.use_report_chart and doc.report_name:
			data = _report_chart_data(doc, company)
		else:
			data = _timeseries_chart_data(doc, company)
	except frappe.PermissionError:
		# e.g. Event Deals Completed needs Sales Invoice read; omit quietly.
		return None

	data = data or {"labels": [], "datasets": []}

	return {
		"name": name,
		"label": _(doc.chart_name or name),
		"type": (custom_options.get("type") or doc.type or "line").lower(),
		"colors": [doc.color] if doc.color else None,
		"options": custom_options,
		"data": data,
	}


def _report_chart_data(doc, company):
	from frappe.desk.query_report import run

	filters = frappe.parse_json(doc.filters_json) or {}
	if not isinstance(filters, dict):
		filters = {}
	if company:
		filters["company"] = company

	result = run(doc.report_name, filters=filters, ignore_prepared_report=True)
	chart = result.get("chart") if isinstance(result, dict) else None
	if not chart:
		return None

	# Report charts ship either {labels, datasets} or nested under {data: {...}}.
	payload = chart.get("data") if isinstance(chart.get("data"), dict) else chart
	return {
		"labels": payload.get("labels") or [],
		"datasets": [
			{
				"name": ds.get("name") or doc.chart_name,
				"values": ds.get("values") or [],
			}
			for ds in (payload.get("datasets") or [])
		],
	}


def _timeseries_chart_data(doc, company):
	from frappe.desk.doctype.dashboard_chart.dashboard_chart import get as get_chart

	filters = frappe.parse_json(doc.filters_json) or []
	if not isinstance(filters, list):
		filters = []

	# Apply company from dynamic_filters_json shape when present.
	dynamic = frappe.parse_json(doc.dynamic_filters_json) or []
	if company and isinstance(dynamic, list):
		for row in dynamic:
			if isinstance(row, (list, tuple)) and len(row) >= 4 and row[1] == "company":
				filters = [f for f in filters if not (isinstance(f, (list, tuple)) and len(f) > 1 and f[1] == "company")]
				filters.append([row[0], "company", "=", company])
				break
	elif company and doc.document_type and frappe.get_meta(doc.document_type).has_field("company"):
		filters = [f for f in filters if not (isinstance(f, (list, tuple)) and len(f) > 1 and f[1] == "company")]
		filters.append([doc.document_type, "company", "=", company])

	config = get_chart(chart_name=doc.name, filters=filters)
	if not config:
		return None

	labels = config.get("labels") or []
	datasets = config.get("datasets") or []
	# Desk returns {name, values} or bare value lists depending on chart type.
	normalized = []
	for ds in datasets:
		if isinstance(ds, dict):
			normalized.append(
				{
					"name": ds.get("name") or doc.chart_name,
					"values": ds.get("values") or [],
				}
			)
		else:
			normalized.append({"name": doc.chart_name, "values": ds})

	return {"labels": labels, "datasets": normalized}


# ---------------------------------------------------------------------------
# Workflow: Lead → Quotation → Booking → Sales
# ---------------------------------------------------------------------------


@frappe.whitelist()
def create_lead(lead_name=None, email_id=None, mobile_no=None, company=None, fields=None):
	"""Create a CRM Lead (first step of the portal funnel).

	``fields`` are DocType fields (including custom fields). Unknown keys are ignored.
	"""
	_require_portal_access()
	from event_bookings.portal.form_layout import apply_doctype_fields

	if isinstance(fields, str):
		fields = json.loads(fields)
	fields = fields or {}
	lead_name = lead_name or fields.get("lead_name")
	if not lead_name:
		lead_name = " ".join(
			part
			for part in (fields.get("first_name"), fields.get("last_name"))
			if part
		).strip()
	if not lead_name:
		lead_name = fields.get("company_name") or fields.get("email_id")
	if not lead_name:
		frappe.throw(_("Lead name is required"))
	if not frappe.has_permission("Lead", "create"):
		frappe.throw(_("You do not have permission to create a Lead."), frappe.PermissionError)

	doc = frappe.new_doc("Lead")
	doc.lead_name = lead_name
	apply_doctype_fields(doc, fields)
	if email_id:
		doc.email_id = email_id
	if mobile_no:
		doc.mobile_no = mobile_no
	company = _company(company or fields.get("company"))
	if company and frappe.get_meta("Lead").has_field("company"):
		doc.company = company
	doc.insert()
	return {"name": doc.name, "lead_name": doc.lead_name}


@frappe.whitelist()
def create_quotation(
	quotation_to,
	party_name,
	items,
	company=None,
	currency=None,
	conversion_rate=None,
	taxes_and_charges=None,
	submit=1,
	fields=None,
):
	"""Create a Quotation for a Lead or Customer — before any Event Booking exists.

	Workflow: Lead → Quotation → Booking → Sales.

	``currency`` / ``conversion_rate`` are optional document-level overrides
	(same fields as Desk Quotation). Default currency is the working company's
	``default_currency``. When currency differs and no rate is sent, ERPNext's
	Currency Exchange lookup fills ``conversion_rate``.
	"""
	_require_portal_access()
	from event_bookings.portal.form_layout import apply_doctype_fields

	if isinstance(items, str):
		items = json.loads(items)
	if isinstance(fields, str):
		fields = json.loads(fields)
	fields = fields or {}
	quotation_to = quotation_to or fields.get("quotation_to")
	party_name = party_name or fields.get("party_name")
	currency = currency if currency is not None else fields.get("currency")
	conversion_rate = (
		conversion_rate if conversion_rate is not None else fields.get("conversion_rate")
	)
	company = company or fields.get("company")
	if not items:
		frappe.throw(_("Add at least one service line to the quotation."))
	if quotation_to not in ("Lead", "Customer"):
		frappe.throw(_("Quotation party must be Lead or Customer."))
	if not party_name:
		frappe.throw(_("Select a Lead or Customer for the quotation."))
	if not frappe.has_permission("Quotation", "create"):
		frappe.throw(_("You do not have permission to create a Quotation."), frappe.PermissionError)
	if not frappe.db.exists(quotation_to, party_name):
		frappe.throw(_("{0} {1} was not found.").format(quotation_to, party_name))

	company = _company(company)
	if not company:
		frappe.throw(_("Set a default Company for this user before creating a quotation."))

	company_currency = _currency_for_company(company)
	doc_currency = (currency or "").strip() or company_currency
	if doc_currency and not frappe.db.exists("Currency", doc_currency):
		frappe.throw(_("Currency {0} was not found.").format(doc_currency))

	template = taxes_and_charges or _default_tax_template(company)

	qt = frappe.new_doc("Quotation")
	qt.quotation_to = quotation_to
	qt.party_name = party_name
	qt.company = company
	qt.currency = doc_currency
	qt.transaction_date = today()
	_apply_conversion_rate(qt, company_currency, conversion_rate)
	# No event_booking yet — booking is created from the submitted quotation.
	if template:
		qt.taxes_and_charges = template

	apply_doctype_fields(qt, fields)
	# Company and party stay the resolved workflow values.
	qt.quotation_to = quotation_to
	qt.party_name = party_name
	qt.company = company
	_append_quotation_items(qt, items)
	qt.insert()
	if cint(submit):
		qt.submit()

	return {
		"quotation": qt.name,
		"quotation_to": qt.quotation_to,
		"party_name": qt.party_name,
		"company": qt.company,
		"docstatus": qt.docstatus,
		"grand_total": qt.grand_total,
		"currency": qt.currency,
		"conversion_rate": qt.conversion_rate,
		"status": qt.status,
	}


@frappe.whitelist()
def get_quotation(name):
	"""Return one Quotation the user can read, plus whether a booking already exists."""
	_require_portal_access()
	if not name:
		frappe.throw(_("Quotation name is required"))
	if not frappe.has_permission("Quotation", "read", name):
		frappe.throw(_("You do not have permission to read this Quotation."), frappe.PermissionError)

	from event_bookings.portal.form_layout import child_row_values, values_for_layout

	doc = frappe.get_doc("Quotation", name)
	booking = frappe.db.get_value(
		"Event Booking", {"quotation": name, "docstatus": ("<", 2)}, "name"
	)
	return {
		"name": doc.name,
		"quotation_to": doc.quotation_to,
		"party_name": doc.party_name,
		"company": doc.company,
		"docstatus": doc.docstatus,
		"status": doc.status,
		"grand_total": doc.grand_total,
		"currency": doc.currency or _currency_for_company(doc.company),
		"conversion_rate": doc.conversion_rate,
		"transaction_date": doc.transaction_date,
		"event_booking": getattr(doc, "event_booking", None) or booking,
		"items": [
			{
				**child_row_values(row.as_dict(), "Quotation Item"),
				"item_name": row.item_name,
				"amount": row.amount,
			}
			for row in doc.items
		],
		**values_for_layout(doc),
	}


@frappe.whitelist()
def create_booking_from_quotation(quotation_name, booking=None):
	"""Create an Event Booking from a submitted Quotation (quotation-first).

	Uses ``make_event_booking``, then fills operational fields and inserts.
	"""
	_require_portal_access()
	if isinstance(booking, str):
		booking = json.loads(booking)
	booking = booking or {}

	from event_bookings.event_bookings.doctype.event_booking.event_booking import (
		make_event_booking,
	)

	from event_bookings.portal.form_layout import apply_doctype_fields

	doc = make_event_booking(quotation_name)
	apply_doctype_fields(doc, booking)

	if not doc.company:
		doc.company = _company()
	if not doc.event_name:
		frappe.throw(_("Event Name is required"))
	if not doc.event_type:
		frappe.throw(_("Event Type is required"))
	if not doc.event_date:
		frappe.throw(_("Event Date is required"))
	if not doc.event_time:
		frappe.throw(_("Event Time is required"))
	if not doc.event_location:
		frappe.throw(_("Event Location is required"))

	doc.insert()
	return get_booking(doc.name)


@frappe.whitelist()
def get_booking(name):
	"""Return one Event Booking the current user can read."""
	_require_portal_access()
	if not name:
		frappe.throw(_("Booking name is required"))
	if not frappe.has_permission("Event Booking", "read", name):
		frappe.throw(_("You do not have permission to read this Event Booking."), frappe.PermissionError)

	from event_bookings.portal.form_layout import values_for_layout

	doc = frappe.get_doc("Event Booking", name)
	payload = {
		"name": doc.name,
		"event_name": doc.event_name,
		"status": doc.status,
		"customer": doc.customer,
		"event_type": doc.event_type,
		"event_date": doc.event_date,
		"event_time": doc.event_time,
		"event_end_time": doc.event_end_time,
		"guest_count": doc.guest_count,
		"event_location": doc.event_location,
		"special_requirements": doc.special_requirements,
		"company": doc.company,
		"cost_center": doc.cost_center,
		"contact_phone": doc.contact_phone,
		"event_planner": doc.event_planner,
		"quotation": doc.quotation,
		"sales_order": doc.sales_order,
		"sales_invoice": doc.sales_invoice,
		"total_estimated": doc.total_estimated,
		"total_actual": doc.total_actual,
		"docstatus": doc.docstatus,
	}
	payload.update(values_for_layout(doc))
	return payload


@frappe.whitelist()
def save_booking(doc):
	"""Update an existing Event Booking, or create one only from a Quotation.

	New bookings must go through ``create_booking_from_quotation``
	(Lead → Quotation → Booking). Status is never accepted from the client.
	"""
	_require_portal_access()
	if isinstance(doc, str):
		doc = json.loads(doc)
	if not isinstance(doc, dict):
		frappe.throw(_("Invalid booking payload"))

	from event_bookings.portal.form_layout import apply_doctype_fields

	name = (doc.get("name") or "").strip() or None
	values = doc

	if not name:
		quotation = (doc.get("quotation") or "").strip()
		if not quotation:
			frappe.throw(
				_("Bookings are created from a submitted Quotation (Lead → Quotation → Booking).")
			)
		return create_booking_from_quotation(quotation, values)

	if not frappe.has_permission("Event Booking", "write", name):
		frappe.throw(
			_("You do not have permission to change this Event Booking."),
			frappe.PermissionError,
		)
	booking = frappe.get_doc("Event Booking", name)
	if booking.docstatus == 2:
		frappe.throw(_("Cancelled bookings cannot be edited from the portal."))
	apply_doctype_fields(booking, values)
	booking.save()
	return get_booking(booking.name)


@frappe.whitelist()
def make_quotation(*args, **kwargs):
	"""Removed: quotations are not created from bookings.

	Workflow is Lead → Quotation → Booking → Sales.
	"""
	frappe.throw(
		_(
			"Quotations come before bookings. Create a Quotation for a Lead or Customer, "
			"then create the Event Booking from that Quotation."
		),
		frappe.ValidationError,
	)


def _append_quotation_items(qt, items):
	from event_bookings.portal.form_layout import child_row_values

	for row in items:
		item_code = (row.get("item_code") or "").strip()
		if not item_code:
			frappe.throw(_("Each quotation line needs an Item."))
		qty = flt(row.get("qty") or 1)
		if qty <= 0:
			frappe.throw(_("Quantity must be greater than zero."))
		line = child_row_values(row, "Quotation Item")
		line["item_code"] = item_code
		line["qty"] = qty
		line["rate"] = flt(row.get("rate"))
		qt.append("items", line)


def _apply_conversion_rate(doc, company_currency, conversion_rate=None):
	"""Set conversion_rate like Desk: 1 when same currency, else lookup or client rate."""
	doc_currency = doc.currency or company_currency
	if not doc_currency or doc_currency == company_currency:
		doc.conversion_rate = 1
		return

	if conversion_rate is not None and flt(conversion_rate) > 0:
		doc.conversion_rate = flt(conversion_rate)
		return

	from erpnext.setup.utils import get_exchange_rate as _erp_get_exchange_rate

	rate = _erp_get_exchange_rate(
		doc_currency,
		company_currency,
		transaction_date=doc.get("transaction_date") or today(),
		args="for_selling",
	)
	if not rate:
		frappe.throw(
			_(
				"No exchange rate found for {0} → {1}. Set Currency Exchange in Desk, "
				"or pass conversion_rate on the form."
			).format(doc_currency, company_currency)
		)
	doc.conversion_rate = flt(rate)


def _default_tax_template(company):
	"""Settings tax profile when present, else company default template."""
	if frappe.get_meta("Event Booking Settings").has_field(
		"default_sales_taxes_and_charges_template"
	):
		template = frappe.db.get_single_value(
			"Event Booking Settings", "default_sales_taxes_and_charges_template"
		)
		if template:
			return template

	return frappe.db.get_value(
		"Sales Taxes and Charges Template",
		{"company": company, "is_default": 1},
		"name",
	) or frappe.db.get_value(
		"Sales Taxes and Charges Template",
		{"company": company},
		"name",
		order_by="modified desc",
	)
