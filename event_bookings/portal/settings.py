# Copyright (c) 2026, I-Varse Technologies NG and contributors
# License: MIT. See license.txt

"""Portal Settings + Reviews + lookup APIs."""

from __future__ import annotations

import json

import frappe
from frappe import _

from event_bookings.portal.api import _company, _require_portal_access, get_company_context

SETTINGS_WRITE_FIELDS = (
	"default_customer_group",
	"default_sales_taxes_and_charges_template",
	"default_warehouse",
	"google_business_location_id",
	"enable_automated_status",
	"auto_executed_after_event_date",
	"pre_event_reminder_days",
	"require_review",
)

LOOKUP_DOCTYPES = {
	"Customer": {"search": ["name", "customer_name"], "title": "customer_name"},
	"Lead": {"search": ["name", "lead_name"], "title": "lead_name"},
	"Supplier": {"search": ["name", "supplier_name"], "title": "supplier_name"},
	"Item": {"search": ["name", "item_name"], "title": "item_name"},
	"Event Type": {"search": ["name"], "title": "name"},
	"Event Booking": {"search": ["name", "event_name"], "title": "event_name"},
	"Sales Taxes and Charges Template": {"search": ["name"], "title": "name"},
	"Customer Group": {"search": ["name"], "title": "name"},
}


def _require_settings_write():
	_require_portal_access()
	roles = frappe.get_roles()
	if not ({"System Manager", "Event Manager"} & set(roles)):
		frappe.throw(_("Only Event Managers can change Settings."), frappe.PermissionError)


@frappe.whitelist()
def get_settings():
	"""Return Event Booking Settings for the portal (token never returned)."""
	_require_portal_access()
	if not frappe.has_permission("Event Booking Settings", "read"):
		frappe.throw(_("No permission to read Settings."), frappe.PermissionError)

	doc = frappe.get_single("Event Booking Settings")
	has_token = False
	if frappe.get_meta("Event Booking Settings").has_field("google_business_profile_token"):
		try:
			has_token = bool(
				doc.get_password("google_business_profile_token", raise_exception=False)
			)
		except Exception:
			has_token = False

	from event_bookings.portal.form_layout import values_for_layout

	payload = values_for_layout(doc, "Event Booking Settings")
	payload.update({
		"default_customer_group": doc.default_customer_group,
		"default_sales_taxes_and_charges_template": doc.get(
			"default_sales_taxes_and_charges_template"
		),
		"default_warehouse": doc.default_warehouse,
		"google_business_location_id": doc.get("google_business_location_id"),
		"google_reviews_last_synced": doc.get("google_reviews_last_synced"),
		"has_google_token": has_token,
		"enable_automated_status": doc.enable_automated_status,
		"auto_executed_after_event_date": doc.auto_executed_after_event_date,
		"pre_event_reminder_days": doc.pre_event_reminder_days,
		"require_review": doc.require_review,
		"company": get_company_context().get("company"),
	})
	return payload


@frappe.whitelist()
def save_settings(doc):
	"""Update Event Booking Settings. Event Manager / System Manager only."""
	_require_settings_write()
	if isinstance(doc, str):
		doc = json.loads(doc)
	if not isinstance(doc, dict):
		frappe.throw(_("Invalid settings payload"))

	from event_bookings.portal.form_layout import apply_doctype_fields

	settings = frappe.get_single("Event Booking Settings")
	apply_doctype_fields(settings, doc)
	for field in SETTINGS_WRITE_FIELDS:
		if field in doc:
			settings.set(field, doc.get(field))

	# Password: only write when a new non-empty token is sent
	token = doc.get("google_business_profile_token")
	if token:
		settings.google_business_profile_token = token

	settings.save()
	return get_settings()


@frappe.whitelist()
def sync_google_reviews():
	"""Manual Google reviews pull (also on scheduler)."""
	_require_settings_write()
	from event_bookings.utils.google_business_reviews import sync_google_reviews as _sync

	return _sync()


@frappe.whitelist()
def get_reviews(company=None, status=None, limit=50):
	"""List Booking Reviews for the working company."""
	_require_portal_access()
	if not frappe.has_permission("Booking Review", "read"):
		frappe.throw(_("No permission to read reviews."), frappe.PermissionError)

	company = _company(company)
	filters = {}
	if company and frappe.get_meta("Booking Review").has_field("company"):
		filters["company"] = company
	if status:
		filters["review_status"] = status

	rows = frappe.get_all(
		"Booking Review",
		filters=filters,
		fields=[
			"name",
			"event_booking",
			"company",
			"reviewer_name",
			"rating",
			"review_text",
			"review_status",
			"is_published",
			"submitted_via",
			"google_review_id",
			"review_date",
			"modified",
		],
		order_by="modified desc",
		limit_page_length=cint_limit(limit),
	)
	return {"company": company, "reviews": rows}


@frappe.whitelist()
def set_review_status(name, status):
	"""Portal wrapper for approve / reject."""
	_require_portal_access()
	from event_bookings.event_bookings.doctype.booking_review.booking_review import (
		set_review_status as _set,
	)

	return _set(name, status)


@frappe.whitelist()
def link_review_booking(name, event_booking):
	"""Attach an Event Booking to a Google (or unlinked) review."""
	_require_portal_access()
	if not frappe.has_permission("Booking Review", "write", name):
		frappe.throw(_("No permission to update this review."), frappe.PermissionError)
	if not frappe.db.exists("Event Booking", event_booking):
		frappe.throw(_("Event Booking not found."))

	company = frappe.db.get_value("Event Booking", event_booking, "company")
	frappe.db.set_value(
		"Booking Review",
		name,
		{"event_booking": event_booking, "company": company},
	)
	return {"name": name, "event_booking": event_booking, "company": company}


@frappe.whitelist()
def lookup(doctype, query=None, filters=None, limit=20):
	"""Lightweight link search for portal pickers."""
	_require_portal_access()
	if doctype not in LOOKUP_DOCTYPES:
		frappe.throw(_("Lookup for {0} is not allowed.").format(doctype))
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(_("No permission to read {0}.").format(doctype), frappe.PermissionError)

	if isinstance(filters, str):
		filters = json.loads(filters)
	filters = filters or {}

	cfg = LOOKUP_DOCTYPES[doctype]
	or_filters = None
	if query:
		or_filters = [[doctype, f, "like", f"%{query}%"] for f in cfg["search"]]

	rows = frappe.get_all(
		doctype,
		filters=filters,
		or_filters=or_filters,
		fields=["name", cfg["title"]],
		limit_page_length=cint_limit(limit, 20),
		order_by="modified desc",
	)
	return [
		{"value": r.name, "label": r.get(cfg["title"]) or r.name, "description": r.name}
		for r in rows
	]


def cint_limit(value, default=50):
	from frappe.utils import cint

	n = cint(value) or default
	return max(1, min(n, 100))
