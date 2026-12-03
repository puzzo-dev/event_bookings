# Copyright (c) 2026, I-Varse Technologies NG and contributors
# License: MIT. See license.txt

"""Portal sales & purchases: SO/SI (+ optional PE), PO/PI (+ optional PE).

Delivery Note and Purchase Receipt are intentionally *not* created here —
they can be posted later from the portal or Desk.
"""

from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, today

from event_bookings.portal.api import (
	_company,
	_currency_for_company,
	_default_tax_template,
	_require_portal_access,
	get_company_context,
)

_FILTER_OPS = {"=", "!=", "like", "not like", "<", ">", "<=", ">="}


def _extra_filters(raw, allowed):
	"""Turn a portal Filter control into get_all filters. Unknown fields are dropped."""
	if isinstance(raw, str):
		raw = json.loads(raw) if raw else {}
	if not isinstance(raw, dict):
		return {}
	out = {}
	for fieldname, spec in raw.items():
		if fieldname not in allowed:
			continue
		if (
			isinstance(spec, (list, tuple))
			and len(spec) == 2
			and spec[0] in _FILTER_OPS
			and spec[1] not in (None, "")
		):
			out[fieldname] = [spec[0], spec[1]]
	return out


SALES_ORDER_STATUSES = [
	"Draft",
	"On Hold",
	"To Pay",
	"To Deliver and Bill",
	"To Bill",
	"To Deliver",
	"Completed",
	"Cancelled",
	"Closed",
]

PURCHASE_ORDER_STATUSES = [
	"Draft",
	"On Hold",
	"To Pay",
	"To Receive and Bill",
	"To Bill",
	"To Receive",
	"Completed",
	"Cancelled",
	"Closed",
	"Delivered",
]


def _parse(doc):
	if isinstance(doc, str):
		doc = json.loads(doc)
	if not isinstance(doc, dict):
		frappe.throw(_("Invalid payload"))
	return doc


def _idempotent_get(kind, token):
	if not token:
		return None
	return frappe.cache().get_value(f"portal_{kind}:{token}")


def _idempotent_set(kind, token, result):
	if token:
		frappe.cache().set_value(f"portal_{kind}:{token}", result, expires_in_sec=86400)


def _assert_booking_ok(booking_name, submit_if_draft=False):
	if not booking_name:
		return
	row = frappe.db.get_value(
		"Event Booking", booking_name, ["name", "status", "docstatus", "company"], as_dict=True
	)
	if not row:
		frappe.throw(_("Event Booking {0} was not found.").format(booking_name))
	if row.docstatus == 2 or row.status == "Cancelled":
		frappe.throw(_("Cannot post against a cancelled Event Booking."))
	if not frappe.has_permission("Event Booking", "read", booking_name):
		frappe.throw(_("No permission on Event Booking {0}.").format(booking_name), frappe.PermissionError)
	# ERPNext link validation requires a submitted booking before SO/SI/PE.
	if submit_if_draft and row.docstatus == 0:
		if not frappe.has_permission("Event Booking", "submit", booking_name):
			frappe.throw(
				_("Submit Event Booking {0} before posting a sale.").format(booking_name),
				frappe.PermissionError,
			)
		frappe.get_doc("Event Booking", booking_name).submit()


def _append_items(doc, items):
	if isinstance(items, str):
		items = json.loads(items)
	if not items:
		frappe.throw(_("Add at least one line."))
	for row in items:
		item_code = (row.get("item_code") or "").strip()
		if not item_code:
			frappe.throw(_("Each line needs an Item."))
		qty = flt(row.get("qty") or 1)
		if qty <= 0:
			frappe.throw(_("Quantity must be greater than zero."))
		rate = flt(row.get("rate"))
		if rate < 0:
			frappe.throw(_("Rate cannot be negative."))
		from event_bookings.portal.form_layout import child_row_values

		line = child_row_values(row, f"{doc.doctype} Item")
		line.update(
			{
				"item_code": item_code,
				"qty": qty,
				"rate": rate,
				"delivery_date": row.get("delivery_date") or doc.get("delivery_date") or today(),
				"schedule_date": row.get("schedule_date") or doc.get("schedule_date") or today(),
			}
		)
		doc.append("items", line)


def _status_counts(doctype, statuses, company):
	"""Count docs per ERPNext status for the working company (incl. zero counts)."""
	rows = frappe.db.sql(
		f"""
		select status, count(name) as count
		from `tab{doctype}`
		where company = %s
		group by status
		""",
		company,
		as_dict=True,
	)
	by_status = {r.status: cint(r.count) for r in rows if r.status}
	cards = [{"title": s, "value": by_status.get(s, 0), "format": "number"} for s in statuses if s]
	for status, count in by_status.items():
		if status not in statuses:
			cards.append({"title": status, "value": count, "format": "number"})
	return cards


# ---------------------------------------------------------------------------
# Sales
# ---------------------------------------------------------------------------


@frappe.whitelist()
def get_sales_overview(company=None, filters=None):
	"""Number cards for every Sales Order status + recent orders."""
	_require_portal_access()
	ctx = get_company_context(company)
	company = ctx["company"]
	if not company:
		frappe.throw(_("Set a default Company for this user."))
	if not frappe.has_permission("Sales Order", "read"):
		frappe.throw(_("No permission to read Sales Orders."), frappe.PermissionError)

	cards = _status_counts("Sales Order", SALES_ORDER_STATUSES, company)
	order_filters = {"company": company}
	order_filters.update(
		_extra_filters(
			filters,
			{"name", "customer", "status", "grand_total", "transaction_date", "currency"},
		)
	)
	orders = frappe.get_all(
		"Sales Order",
		filters=order_filters,
		fields=[
			"name",
			"customer",
			"status",
			"grand_total",
			"currency",
			"transaction_date",
			"per_billed",
			"per_delivered",
			"event_booking",
		],
		order_by="modified desc",
		limit_page_length=40,
	)
	return {
		"company": company,
		"currency": ctx["currency"],
		"cards": cards,
		"orders": orders,
	}


@frappe.whitelist()
def post_sale(doc):
	"""Create Sales Order + Sales Invoice; optional Payment Entry.

	Does **not** create a Delivery Note — that can be posted later.
	``record_payment`` checkbox controls whether a PE is created; paid amount
	may be partial (0 < paid <= outstanding).
	"""
	_require_portal_access()
	doc = _parse(doc)
	token = (doc.get("client_token") or "").strip()
	cached = _idempotent_get("post_sale", token)
	if cached:
		return cached

	if not frappe.has_permission("Sales Order", "create"):
		frappe.throw(_("No permission to create a Sales Order."), frappe.PermissionError)
	if not frappe.has_permission("Sales Invoice", "create"):
		frappe.throw(_("No permission to create a Sales Invoice."), frappe.PermissionError)

	company = _company(doc.get("company"))
	if not company:
		frappe.throw(_("Set a default Company before posting a sale."))

	booking = (doc.get("event_booking") or "").strip() or None
	quotation = (doc.get("quotation") or "").strip() or None
	_assert_booking_ok(booking, submit_if_draft=True)

	record_payment = cint(doc.get("record_payment"))
	paid_amount = flt(doc.get("paid_amount"))
	if record_payment:
		if paid_amount <= 0:
			frappe.throw(_("Enter an amount greater than zero to record payment."))
		if not (doc.get("reference_no") or "").strip():
			frappe.throw(_("Transaction / reference number is required when recording payment."))
		if not (doc.get("mode_of_payment") or "").strip():
			frappe.throw(_("Mode of Payment is required when recording payment."))
		if not frappe.has_permission("Payment Entry", "create"):
			frappe.throw(_("No permission to create a Payment Entry."), frappe.PermissionError)

	try:
		so = _build_sales_order(doc, company, booking, quotation)
		so.insert()
		so.submit()

		from erpnext.selling.doctype.sales_order.sales_order import make_sales_invoice

		si = make_sales_invoice(so.name)
		si.update_stock = 0  # Delivery Note later
		if booking and hasattr(si, "event_booking"):
			si.event_booking = booking
		si.insert()
		si.submit()

		pe_name = None
		if record_payment:
			pe_name = _submit_payment_against(
				"Sales Invoice",
				si.name,
				paid_amount=paid_amount,
				mode_of_payment=doc.get("mode_of_payment"),
				reference_no=doc.get("reference_no"),
				payment_date=doc.get("payment_date"),
				event_booking=booking,
			)

		booking_status = None
		if booking:
			booking_status = frappe.db.get_value("Event Booking", booking, "status")

		result = {
			"sales_order": so.name,
			"sales_invoice": si.name,
			"payment_entry": pe_name,
			"delivery_note": None,
			"grand_total": si.grand_total,
			"outstanding_amount": frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount"),
			"currency": si.currency,
			"conversion_rate": si.conversion_rate,
			"sales_order_status": frappe.db.get_value("Sales Order", so.name, "status"),
			"event_booking": booking,
			"booking_status": booking_status,
		}
		_idempotent_set("post_sale", token, result)
		return result
	except Exception:
		frappe.db.rollback()
		raise


def _build_sales_order(doc, company, booking, quotation):
	from event_bookings.event_bookings.doctype.event_booking.event_booking import (
		make_sales_order as booking_make_so,
	)

	so = None
	if booking:
		so = booking_make_so(booking)
	elif quotation:
		from erpnext.selling.doctype.quotation.quotation import make_sales_order as qtn_make_so

		so = qtn_make_so(quotation)
		if booking and hasattr(so, "event_booking"):
			so.event_booking = booking
	else:
		so = frappe.new_doc("Sales Order")
		customer = (doc.get("customer") or "").strip()
		if not customer:
			frappe.throw(_("Customer is required when there is no booking or quotation."))
		so.customer = customer

	so.company = company
	so.transaction_date = doc.get("transaction_date") or today()
	so.delivery_date = doc.get("delivery_date") or so.delivery_date or today()

	company_currency = _currency_for_company(company)
	currency = (doc.get("currency") or "").strip() or so.currency or company_currency
	so.currency = currency
	if currency == company_currency:
		so.conversion_rate = 1
	elif doc.get("conversion_rate"):
		so.conversion_rate = flt(doc.get("conversion_rate"))

	template = doc.get("taxes_and_charges") or _default_tax_template(company)
	if template:
		so.taxes_and_charges = template

	# Replace / fill items when client sent lines (or SO has none).
	items = doc.get("items")
	if items or not so.get("items"):
		so.set("items", [])
		_append_items(so, items or [])

	if booking and hasattr(so, "event_booking"):
		so.event_booking = booking

	return so


@frappe.whitelist()
def record_sale_payment(sales_invoice, paid_amount, mode_of_payment, reference_no, payment_date=None):
	"""Record (partial or full) payment against an existing Sales Invoice."""
	_require_portal_access()
	if not sales_invoice:
		frappe.throw(_("Sales Invoice is required"))
	if not frappe.has_permission("Sales Invoice", "write", sales_invoice):
		frappe.throw(_("No permission on this Sales Invoice."), frappe.PermissionError)

	paid_amount = flt(paid_amount)
	if paid_amount <= 0:
		frappe.throw(_("Paid amount must be greater than zero."))
	if not (reference_no or "").strip():
		frappe.throw(_("Transaction / reference number is required."))
	if not (mode_of_payment or "").strip():
		frappe.throw(_("Mode of Payment is required."))

	outstanding = flt(frappe.db.get_value("Sales Invoice", sales_invoice, "outstanding_amount"))
	if paid_amount > outstanding + 0.0001:
		frappe.throw(
			_("Paid amount {0} cannot exceed outstanding {1}.").format(paid_amount, outstanding)
		)

	booking = None
	if frappe.get_meta("Sales Invoice").has_field("event_booking"):
		booking = frappe.db.get_value("Sales Invoice", sales_invoice, "event_booking")

	pe_name = _submit_payment_against(
		"Sales Invoice",
		sales_invoice,
		paid_amount=paid_amount,
		mode_of_payment=mode_of_payment,
		reference_no=reference_no,
		payment_date=payment_date,
		event_booking=booking,
	)
	return {
		"payment_entry": pe_name,
		"sales_invoice": sales_invoice,
		"outstanding_amount": frappe.db.get_value(
			"Sales Invoice", sales_invoice, "outstanding_amount"
		),
		"booking_status": (
			frappe.db.get_value("Event Booking", booking, "status") if booking else None
		),
	}


@frappe.whitelist()
def create_delivery_note(sales_order, submit=1):
	"""Create Delivery Note later from a submitted Sales Order (not part of post_sale)."""
	_require_portal_access()
	if not sales_order:
		frappe.throw(_("Sales Order is required"))
	if not frappe.has_permission("Delivery Note", "create"):
		frappe.throw(_("No permission to create a Delivery Note."), frappe.PermissionError)

	from erpnext.selling.doctype.sales_order.sales_order import make_delivery_note

	dn = make_delivery_note(sales_order)
	booking = None
	if frappe.get_meta("Sales Order").has_field("event_booking"):
		booking = frappe.db.get_value("Sales Order", sales_order, "event_booking")
	if booking and frappe.get_meta("Delivery Note").has_field("event_booking"):
		dn.event_booking = booking
	dn.insert()
	if cint(submit):
		dn.submit()
	return {
		"delivery_note": dn.name,
		"sales_order": sales_order,
		"docstatus": dn.docstatus,
		"sales_order_status": frappe.db.get_value("Sales Order", sales_order, "status"),
	}


# ---------------------------------------------------------------------------
# Purchases
# ---------------------------------------------------------------------------


@frappe.whitelist()
def get_purchases_overview(company=None, filters=None):
	"""Number cards for every Purchase Order status + recent orders."""
	_require_portal_access()
	ctx = get_company_context(company)
	company = ctx["company"]
	if not company:
		frappe.throw(_("Set a default Company for this user."))
	if not frappe.has_permission("Purchase Order", "read"):
		frappe.throw(_("No permission to read Purchase Orders."), frappe.PermissionError)

	cards = _status_counts("Purchase Order", PURCHASE_ORDER_STATUSES, company)
	order_filters = {"company": company}
	order_filters.update(
		_extra_filters(
			filters,
			{"name", "supplier", "status", "grand_total", "transaction_date", "currency"},
		)
	)
	orders = frappe.get_all(
		"Purchase Order",
		filters=order_filters,
		fields=[
			"name",
			"supplier",
			"status",
			"grand_total",
			"currency",
			"transaction_date",
			"per_billed",
			"per_received",
			"event_booking",
		],
		order_by="modified desc",
		limit_page_length=40,
	)
	return {
		"company": company,
		"currency": ctx["currency"],
		"cards": cards,
		"orders": orders,
	}


@frappe.whitelist()
def post_purchase(doc):
	"""Create Purchase Order + Purchase Invoice; optional Payment Entry (Pay).

	Does **not** create a Purchase Receipt — that can be posted later.
	"""
	_require_portal_access()
	doc = _parse(doc)
	token = (doc.get("client_token") or "").strip()
	cached = _idempotent_get("post_purchase", token)
	if cached:
		return cached

	if not frappe.has_permission("Purchase Order", "create"):
		frappe.throw(_("No permission to create a Purchase Order."), frappe.PermissionError)
	if not frappe.has_permission("Purchase Invoice", "create"):
		frappe.throw(_("No permission to create a Purchase Invoice."), frappe.PermissionError)

	company = _company(doc.get("company"))
	if not company:
		frappe.throw(_("Set a default Company before posting a purchase."))

	booking = (doc.get("event_booking") or "").strip() or None
	_assert_booking_ok(booking)

	record_payment = cint(doc.get("record_payment"))
	paid_amount = flt(doc.get("paid_amount"))
	if record_payment:
		if paid_amount <= 0:
			frappe.throw(_("Enter an amount greater than zero to record payment."))
		if not (doc.get("reference_no") or "").strip():
			frappe.throw(_("Transaction / reference number is required when recording payment."))
		if not (doc.get("mode_of_payment") or "").strip():
			frappe.throw(_("Mode of Payment is required when recording payment."))
		if not frappe.has_permission("Payment Entry", "create"):
			frappe.throw(_("No permission to create a Payment Entry."), frappe.PermissionError)

	supplier = (doc.get("supplier") or "").strip()
	if not supplier:
		frappe.throw(_("Supplier is required."))

	try:
		po = frappe.new_doc("Purchase Order")
		po.supplier = supplier
		po.company = company
		po.transaction_date = doc.get("transaction_date") or today()
		po.schedule_date = doc.get("schedule_date") or today()

		company_currency = _currency_for_company(company)
		currency = (doc.get("currency") or "").strip() or company_currency
		po.currency = currency
		if currency == company_currency:
			po.conversion_rate = 1
		elif doc.get("conversion_rate"):
			po.conversion_rate = flt(doc.get("conversion_rate"))

		if booking and hasattr(po, "event_booking"):
			po.event_booking = booking

		_append_items(po, doc.get("items"))
		po.insert()
		po.submit()

		from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_invoice
		from event_bookings.portal.form_layout import apply_doctype_fields

		apply_doctype_fields(po, doc)
		po.company = company
		po.supplier = supplier

		pi = make_purchase_invoice(po.name)
		pi.update_stock = 0  # Purchase Receipt later
		if booking and hasattr(pi, "event_booking"):
			pi.event_booking = booking
		pi.insert()
		pi.submit()

		pe_name = None
		if record_payment:
			pe_name = _submit_payment_against(
				"Purchase Invoice",
				pi.name,
				paid_amount=paid_amount,
				mode_of_payment=doc.get("mode_of_payment"),
				reference_no=doc.get("reference_no"),
				payment_date=doc.get("payment_date"),
				event_booking=booking,
			)

		result = {
			"purchase_order": po.name,
			"purchase_invoice": pi.name,
			"payment_entry": pe_name,
			"purchase_receipt": None,
			"grand_total": pi.grand_total,
			"outstanding_amount": frappe.db.get_value(
				"Purchase Invoice", pi.name, "outstanding_amount"
			),
			"currency": pi.currency,
			"conversion_rate": pi.conversion_rate,
			"purchase_order_status": frappe.db.get_value("Purchase Order", po.name, "status"),
			"event_booking": booking,
		}
		_idempotent_set("post_purchase", token, result)
		return result
	except Exception:
		frappe.db.rollback()
		raise


@frappe.whitelist()
def record_purchase_payment(
	purchase_invoice, paid_amount, mode_of_payment, reference_no, payment_date=None
):
	"""Record (partial or full) payment against an existing Purchase Invoice."""
	_require_portal_access()
	if not purchase_invoice:
		frappe.throw(_("Purchase Invoice is required"))
	paid_amount = flt(paid_amount)
	if paid_amount <= 0:
		frappe.throw(_("Paid amount must be greater than zero."))
	if not (reference_no or "").strip():
		frappe.throw(_("Transaction / reference number is required."))
	if not (mode_of_payment or "").strip():
		frappe.throw(_("Mode of Payment is required."))

	outstanding = flt(
		frappe.db.get_value("Purchase Invoice", purchase_invoice, "outstanding_amount")
	)
	if paid_amount > outstanding + 0.0001:
		frappe.throw(
			_("Paid amount {0} cannot exceed outstanding {1}.").format(paid_amount, outstanding)
		)

	booking = None
	if frappe.get_meta("Purchase Invoice").has_field("event_booking"):
		booking = frappe.db.get_value("Purchase Invoice", purchase_invoice, "event_booking")

	pe_name = _submit_payment_against(
		"Purchase Invoice",
		purchase_invoice,
		paid_amount=paid_amount,
		mode_of_payment=mode_of_payment,
		reference_no=reference_no,
		payment_date=payment_date,
		event_booking=booking,
	)
	return {
		"payment_entry": pe_name,
		"purchase_invoice": purchase_invoice,
		"outstanding_amount": frappe.db.get_value(
			"Purchase Invoice", purchase_invoice, "outstanding_amount"
		),
	}


@frappe.whitelist()
def create_purchase_receipt(purchase_order, submit=1):
	"""Create Purchase Receipt later from a submitted Purchase Order."""
	_require_portal_access()
	if not purchase_order:
		frappe.throw(_("Purchase Order is required"))
	if not frappe.has_permission("Purchase Receipt", "create"):
		frappe.throw(_("No permission to create a Purchase Receipt."), frappe.PermissionError)

	from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt

	pr = make_purchase_receipt(purchase_order)
	booking = None
	if frappe.get_meta("Purchase Order").has_field("event_booking"):
		booking = frappe.db.get_value("Purchase Order", purchase_order, "event_booking")
	if booking and frappe.get_meta("Purchase Receipt").has_field("event_booking"):
		pr.event_booking = booking
	pr.insert()
	if cint(submit):
		pr.submit()
	return {
		"purchase_receipt": pr.name,
		"purchase_order": purchase_order,
		"docstatus": pr.docstatus,
		"purchase_order_status": frappe.db.get_value("Purchase Order", purchase_order, "status"),
	}


def _submit_payment_against(
	dt,
	dn,
	paid_amount,
	mode_of_payment,
	reference_no,
	payment_date=None,
	event_booking=None,
):
	from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

	outstanding = flt(frappe.db.get_value(dt, dn, "outstanding_amount"))
	if paid_amount > outstanding + 0.0001:
		frappe.throw(
			_("Paid amount {0} cannot exceed outstanding {1}.").format(paid_amount, outstanding)
		)

	pe = get_payment_entry(dt, dn, party_amount=paid_amount)
	pe.mode_of_payment = mode_of_payment
	pe.reference_no = reference_no
	pe.reference_date = payment_date or today()
	if event_booking and hasattr(pe, "event_booking"):
		pe.event_booking = event_booking
	# Keep allocated amount at paid_amount for partials
	if pe.references:
		pe.references[0].allocated_amount = paid_amount
	pe.insert()
	pe.submit()
	return pe.name
