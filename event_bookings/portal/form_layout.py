# Copyright (c) 2026, I-Varse Technologies NG and contributors
# License: MIT. See license.txt

"""Portal forms are the connected DocType.

Labels, field types, options, and custom fields come from DocType meta
(Customize Form). The portal does not invent inputs. A custom field added on
Quotation appears on the quotation form because it exists on Quotation.
"""

from __future__ import annotations

import json

import frappe
from frappe import _

from event_bookings.portal.api import _require_portal_access

# Standard fields the portal workflow shows. Anything else on the DocType is
# included only when it is a custom field (Customize Form).
PORTAL_FIELDS = {
	"Lead": (
		"salutation",
		"first_name",
		"last_name",
		"lead_name",
		"email_id",
		"mobile_no",
		"gender",
		"company_name",
		"website",
		"no_of_employees",
		"territory",
		"annual_revenue",
		"industry",
		"status",
		"lead_owner",
		"company",
		"source",
	),
	"Quotation": (
		"quotation_to",
		"party_name",
		"company",
		"currency",
		"conversion_rate",
		"transaction_date",
		"valid_till",
		"order_type",
	),
	"Quotation Item": ("item_code", "qty", "rate", "uom"),
	"Event Booking": (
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
		"quotation",
	),
	"Sales Order": (
		"company",
		"customer",
		"currency",
		"conversion_rate",
		"delivery_date",
		"event_booking",
	),
	"Sales Order Item": ("item_code", "qty", "rate", "uom"),
	"Purchase Order": (
		"company",
		"supplier",
		"currency",
		"conversion_rate",
		"schedule_date",
		"event_booking",
	),
	"Purchase Order Item": ("item_code", "qty", "rate", "uom"),
	"Payment Entry": (
		"paid_amount",
		"mode_of_payment",
		"reference_no",
		"reference_date",
	),
	"Event Booking Settings": (
		"default_customer_group",
		"default_sales_taxes_and_charges_template",
		"default_warehouse",
		"enable_automated_status",
		"auto_executed_after_event_date",
		"pre_event_reminder_days",
		"require_review",
		"google_business_location_id",
		"google_business_profile_token",
	),
	"Booking Review": ("event_booking",),
}

LAYOUT_TYPES = {
	"Tab Break",
	"Section Break",
	"Column Break",
	"Fold",
	"HTML",
	"Button",
	"Heading",
}

BLOCKED_FIELDS = {
	"name",
	"owner",
	"creation",
	"modified",
	"modified_by",
	"docstatus",
	"idx",
	"amended_from",
	"naming_series",
}


def _include_field(df, allowed, doctype):
	if df.hidden or df.fieldname in BLOCKED_FIELDS:
		return False
	# Event Booking status is advanced by documents, not typed on the portal form.
	if df.fieldname == "status" and doctype == "Event Booking":
		return False
	if df.fieldtype in LAYOUT_TYPES or df.fieldtype == "Table":
		return False
	if df.fieldname in allowed:
		return True
	return bool(df.get("is_custom_field"))


def _serialize_field(df):
	options = df.options
	if df.fieldtype == "Select" and options:
		options = [
			{"label": _(option) if option else "", "value": option}
			for option in options.split("\n")
			if option != ""
		]
	return {
		"fieldname": df.fieldname,
		"label": _(df.label or df.fieldname),
		"fieldtype": df.fieldtype,
		"options": options,
		"reqd": df.reqd,
		"description": _(df.description) if df.description else "",
		"read_only": df.read_only,
		"placeholder": df.get("placeholder") or "",
	}


def _require_layout_write():
	_require_portal_access()
	roles = set(frappe.get_roles())
	if not roles & {"System Manager", "Event Manager"}:
		frappe.throw(_("Only Event Managers can change form layouts."), frappe.PermissionError)


def _load_layouts():
	meta = frappe.get_meta("Event Booking Settings")
	if not meta.has_field("portal_form_layouts"):
		return {}
	raw = frappe.db.get_single_value("Event Booking Settings", "portal_form_layouts")
	if not raw:
		return {}
	try:
		data = json.loads(raw)
	except (TypeError, ValueError):
		return {}
	return data if isinstance(data, dict) else {}


def _store_layouts(data):
	if not frappe.get_meta("Event Booking Settings").has_field("portal_form_layouts"):
		frappe.throw(_("Reload Event Booking Settings before saving a form layout."))
	frappe.db.set_single_value(
		"Event Booking Settings", "portal_form_layouts", json.dumps(data)
	)


def _saved_layout(doctype):
	"""Saved tabs, a legacy fieldname list, or None."""
	saved = _load_layouts().get(doctype)
	if isinstance(saved, dict) and isinstance(saved.get("tabs"), list):
		return saved["tabs"]
	if isinstance(saved, list):
		return saved
	return None


# Quick-entry shape for Lead, matching the CRM create dialog: three columns.
DEFAULT_TABS = {
	"Lead": [
		{
			"label": "",
			"name": "tab_lead",
			"sections": [
				{
					"label": "",
					"name": "section_lead_name",
					"opened": True,
					"hideBorder": True,
					"columns": [
						{"name": "col_salutation", "fields": ["salutation", "email_id"]},
						{"name": "col_first", "fields": ["first_name", "mobile_no"]},
						{"name": "col_last", "fields": ["last_name", "gender"]},
					],
				},
				{
					"label": "",
					"name": "section_lead_org",
					"opened": True,
					"columns": [
						{"name": "col_org", "fields": ["company_name", "territory"]},
						{"name": "col_web", "fields": ["website", "annual_revenue"]},
						{"name": "col_size", "fields": ["no_of_employees", "industry"]},
					],
				},
				{
					"label": "",
					"name": "section_lead_status",
					"opened": True,
					"columns": [
						{"name": "col_status", "fields": ["status"]},
						{"name": "col_owner", "fields": ["lead_owner"]},
					],
				},
			],
		}
	],
}


def _usable_field(df, doctype):
	if not df or df.hidden or df.fieldname in BLOCKED_FIELDS:
		return False
	if df.fieldname == "status" and doctype == "Event Booking":
		return False
	if df.fieldtype in LAYOUT_TYPES or df.fieldtype in ("Table", "Table MultiSelect"):
		return False
	return True


def _walk(doctype):
	meta = frappe.get_meta(doctype)
	allowed = set(PORTAL_FIELDS.get(doctype) or ())
	sections = []
	tables = []
	section = None
	column = None

	def ensure_section(label=""):
		nonlocal section, column
		section = {"label": label or "", "columns": []}
		sections.append(section)
		column = {"fields": []}
		section["columns"].append(column)

	def ensure_column():
		nonlocal column
		if section is None:
			ensure_section()
		column = {"fields": []}
		section["columns"].append(column)

	if meta.fields and meta.fields[0].fieldtype not in ("Tab Break", "Section Break"):
		ensure_section()

	for df in meta.fields:
		if df.fieldtype == "Tab Break":
			ensure_section(df.label or "")
		elif df.fieldtype == "Section Break":
			ensure_section(df.label or "")
		elif df.fieldtype == "Column Break":
			ensure_column()
		elif df.fieldtype == "Table" and (
			df.fieldname in allowed or df.get("is_custom_field")
		):
			if df.options and frappe.db.exists("DocType", df.options):
				child_sections, _child_tables = _walk(df.options)
				child_fields = [
					field
					for sec in child_sections
					for col in sec["columns"]
					for field in col["fields"]
				]
				tables.append(
					{
						"fieldname": df.fieldname,
						"label": _(df.label or df.fieldname),
						"child_doctype": df.options,
						"fields": child_fields,
					}
				)
		elif _include_field(df, allowed, doctype):
			if section is None:
				ensure_section()
			column["fields"].append(_serialize_field(df))

	sections = [
		{
			"label": sec["label"],
			"columns": [col for col in sec["columns"] if col["fields"]],
		}
		for sec in sections
		if any(col["fields"] for col in sec["columns"])
	]
	return sections, tables


def _new_name(prefix):
	return f"{prefix}_{frappe.generate_hash(length=6)}"


def _sections_to_tabs(sections):
	tabs = [
		{
			"label": "",
			"name": "tab_default",
			"sections": [],
		}
	]
	for index, section in enumerate(sections):
		tabs[0]["sections"].append(
			{
				"label": section.get("label") or "",
				"name": f"section_{index}",
				"opened": True,
				"hideBorder": index == 0,
				"columns": [
					{
						"name": f"column_{index}_{col_index}",
						"fields": [field["fieldname"] for field in column.get("fields") or []],
					}
					for col_index, column in enumerate(section.get("columns") or [])
				],
			}
		)
	if not tabs[0]["sections"]:
		tabs[0]["sections"].append(
			{
				"label": "",
				"name": "section_0",
				"opened": True,
				"hideBorder": True,
				"columns": [{"name": "column_0", "fields": []}],
			}
		)
	return tabs


def _single_column_tab(fieldnames):
	return [
		{
			"label": "",
			"name": "tab_default",
			"sections": [
				{
					"label": "",
					"name": "section_0",
					"opened": True,
					"hideBorder": True,
					"columns": [{"name": "column_0", "fields": list(fieldnames)}],
				}
			],
		}
	]


def _raw_tabs(doctype):
	saved = _saved_layout(doctype)
	if isinstance(saved, list) and saved and isinstance(saved[0], str):
		return _single_column_tab(saved)
	if isinstance(saved, list) and saved and isinstance(saved[0], dict):
		return saved
	if doctype in DEFAULT_TABS:
		return DEFAULT_TABS[doctype]
	sections, _tables = _walk(doctype)
	return _sections_to_tabs(sections)


def _materialize_tabs(doctype, tabs):
	meta = frappe.get_meta(doctype)
	out = []
	for tab in tabs or []:
		sections = []
		for section in tab.get("sections") or []:
			columns = []
			for column in section.get("columns") or []:
				fields = []
				for item in column.get("fields") or []:
					fieldname = item if isinstance(item, str) else (item or {}).get("fieldname")
					df = meta.get_field(fieldname) if fieldname else None
					if _usable_field(df, doctype):
						fields.append(_serialize_field(df))
				columns.append({"name": column.get("name") or _new_name("column"), "fields": fields})
			if not columns:
				columns = [{"name": _new_name("column"), "fields": []}]
			sections.append(
				{
					"label": section.get("label") or "",
					"name": section.get("name") or _new_name("section"),
					"opened": True if section.get("opened", True) else False,
					"hideBorder": bool(section.get("hideBorder")),
					"hideLabel": bool(section.get("hideLabel")),
					"collapsible": bool(section.get("collapsible")),
					"columns": columns,
				}
			)
		out.append(
			{
				"label": tab.get("label") or "",
				"name": tab.get("name") or _new_name("tab"),
				"sections": sections,
			}
		)
	return out or _sections_to_tabs([])


def _flatten_sections(tabs):
	sections = []
	for tab in tabs:
		for index, section in enumerate(tab.get("sections") or []):
			columns = [
				{"name": column.get("name"), "fields": column.get("fields") or []}
				for column in section.get("columns") or []
				if column.get("fields")
			]
			if columns:
				sections.append(
					{
						"label": "" if section.get("hideLabel") else (section.get("label") or ""),
						"hideBorder": bool(section.get("hideBorder")) or index == 0 and not sections,
						"columns": columns,
					}
				)
	return sections


@frappe.whitelist()
def get_form_layout(doctype):
	"""Sections, columns, and fields for a portal form, from DocType meta."""
	_require_portal_access()
	if not doctype or not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType {0} was not found.").format(doctype))
	if not frappe.has_permission(doctype, "read"):
		frappe.throw(
			_("You do not have permission to read {0}.").format(doctype),
			frappe.PermissionError,
		)
	tabs = _materialize_tabs(doctype, _raw_tabs(doctype))
	_sections, tables = _walk(doctype)
	return {
		"doctype": doctype,
		"tabs": tabs,
		"sections": _flatten_sections(tabs),
		"tables": tables,
		"customized": _saved_layout(doctype) is not None,
	}


@frappe.whitelist()
def get_available_fields(doctype):
	"""Every field on the DocType that can be placed on the portal form."""
	_require_portal_access()
	if not doctype or not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType {0} was not found.").format(doctype))
	meta = frappe.get_meta(doctype)
	return [_serialize_field(df) for df in meta.fields if _usable_field(df, doctype)]


def _clean_tabs(doctype, tabs):
	meta = frappe.get_meta(doctype)
	seen = set()
	clean = []
	for tab in tabs or []:
		sections = []
		for section in tab.get("sections") or []:
			columns = []
			for column in section.get("columns") or []:
				fields = []
				for item in column.get("fields") or []:
					fieldname = item if isinstance(item, str) else (item or {}).get("fieldname")
					if not fieldname or fieldname in seen:
						continue
					df = meta.get_field(fieldname)
					if not _usable_field(df, doctype):
						frappe.throw(_("{0} is not a field on {1}.").format(fieldname, doctype))
					seen.add(fieldname)
					fields.append(fieldname)
				columns.append({"name": column.get("name") or _new_name("column"), "fields": fields})
			if not columns:
				columns = [{"name": _new_name("column"), "fields": []}]
			sections.append(
				{
					"label": section.get("label") or "",
					"name": section.get("name") or _new_name("section"),
					"opened": True if section.get("opened", True) else False,
					"hideBorder": bool(section.get("hideBorder")),
					"hideLabel": bool(section.get("hideLabel")),
					"collapsible": bool(section.get("collapsible")),
					"columns": columns,
				}
			)
		clean.append(
			{
				"label": tab.get("label") or "",
				"name": tab.get("name") or _new_name("tab"),
				"sections": sections,
			}
		)
	if not clean:
		frappe.throw(_("Add at least one tab before saving this layout."))
	return clean


@frappe.whitelist()
def save_form_layout(doctype, fields=None, layout=None):
	"""Save which DocType fields appear on a portal form, and how they are arranged.

	The field has to exist on the DocType. `layout` is the quick-entry tabs,
	sections, and columns. `fields` is the older flat list.
	"""
	_require_layout_write()
	if isinstance(fields, str):
		fields = json.loads(fields) if fields else None
	if isinstance(layout, str):
		layout = json.loads(layout) if layout else None
	if not doctype or not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType {0} was not found.").format(doctype))

	layouts = _load_layouts()
	if layout is not None:
		if not isinstance(layout, list):
			frappe.throw(_("Layout must be a list of tabs."))
		layouts[doctype] = {"tabs": _clean_tabs(doctype, layout)}
	else:
		if not isinstance(fields, list):
			frappe.throw(_("Fields must be a list of field names."))
		meta = frappe.get_meta(doctype)
		clean = []
		for fieldname in fields:
			df = meta.get_field(fieldname)
			if not _usable_field(df, doctype):
				frappe.throw(_("{0} is not a field on {1}.").format(fieldname, doctype))
			if fieldname not in clean:
				clean.append(fieldname)
		layouts[doctype] = clean
	_store_layouts(layouts)
	return get_form_layout(doctype)


DASHBOARD_KEY = "__dashboard"


def get_dashboard_layout():
	"""Saved dashboard grid, or card/chart names, or None when still default."""
	saved = _load_layouts().get(DASHBOARD_KEY)
	if not isinstance(saved, dict):
		return None
	items = []
	for item in saved.get("items") or []:
		if not isinstance(item, dict):
			continue
		layout = item.get("layout") if isinstance(item.get("layout"), dict) else {}
		items.append(
			{
				"id": item.get("id") or item.get("name") or frappe.generate_hash(length=8),
				"type": item.get("type") or "number_chart",
				"name": item.get("name") or "",
				"layout": {
					"i": layout.get("i") or item.get("id"),
					"x": cint_layout(layout.get("x")),
					"y": cint_layout(layout.get("y")),
					"w": cint_layout(layout.get("w"), 4),
					"h": cint_layout(layout.get("h"), 2),
				},
			}
		)
	return {
		"cards": [name for name in saved.get("cards") or [] if isinstance(name, str)],
		"charts": [name for name in saved.get("charts") or [] if isinstance(name, str)],
		"items": items,
	}


def cint_layout(value, default=0):
	try:
		return int(value)
	except (TypeError, ValueError):
		return default


@frappe.whitelist()
def save_dashboard_layout(cards=None, charts=None, items=None):
	"""Remember the dashboard grid: cards, charts, and spacers with positions."""
	_require_layout_write()
	if isinstance(cards, str):
		cards = json.loads(cards) if cards else []
	if isinstance(charts, str):
		charts = json.loads(charts) if charts else []
	if isinstance(items, str):
		items = json.loads(items) if items else []
	layouts = _load_layouts()
	payload = {
		"cards": list(dict.fromkeys(cards or [])),
		"charts": list(dict.fromkeys(charts or [])),
	}
	if items is not None:
		payload["items"] = items
		payload["cards"] = [
			item.get("name")
			for item in items
			if isinstance(item, dict) and item.get("type") == "number_chart" and item.get("name")
		]
		payload["charts"] = [
			item.get("name")
			for item in items
			if isinstance(item, dict)
			and item.get("type") not in ("number_chart", "spacer")
			and item.get("name")
		]
	layouts[DASHBOARD_KEY] = payload
	_store_layouts(layouts)
	return get_dashboard_layout()


PAGE_CARD_KEYS = {
	"sales": "__sales_cards",
	"purchases": "__purchase_cards",
}


def _page_card_key(page):
	key = PAGE_CARD_KEYS.get(page)
	if not key:
		frappe.throw(_("Unknown page."))
	return key


def _page_card_items(saved):
	"""Normalize a saved Sales/Purchases card list, including older title-only lists."""
	items = []
	seen = set()
	for index, row in enumerate(saved):
		layout = {}
		if isinstance(row, str):
			title = row
		elif isinstance(row, dict) and isinstance(row.get("title"), str):
			title = row["title"]
			layout = row.get("layout") if isinstance(row.get("layout"), dict) else {}
		else:
			continue
		if not title or title in seen:
			continue
		seen.add(title)
		items.append(
			{
				"title": title,
				"layout": {
					"i": title,
					"x": cint_layout(layout.get("x"), (index % 5) * 4),
					"y": cint_layout(layout.get("y"), (index // 5) * 3),
					"w": max(cint_layout(layout.get("w"), 4), 2),
					"h": max(cint_layout(layout.get("h"), 3), 2),
				},
			}
		)
	return items


@frappe.whitelist()
def get_page_cards(page):
	"""Saved status cards for Sales or Purchases, with grid position and size."""
	_require_portal_access()
	saved = _load_layouts().get(_page_card_key(page))
	if not isinstance(saved, list):
		return {"cards": None, "customized": False}
	return {"cards": _page_card_items(saved), "customized": True}


@frappe.whitelist()
def save_page_cards(page, cards=None):
	"""Remember which status cards show on Sales or Purchases, and where they sit."""
	_require_layout_write()
	if isinstance(cards, str):
		cards = json.loads(cards) if cards else []
	if not isinstance(cards, list):
		frappe.throw(_("Cards must be a list."))
	layouts = _load_layouts()
	layouts[_page_card_key(page)] = _page_card_items(cards)
	_store_layouts(layouts)
	return get_page_cards(page)


@frappe.whitelist()
def reset_page_cards(page):
	"""Show every status card on Sales or Purchases again."""
	_require_layout_write()
	layouts = _load_layouts()
	layouts.pop(_page_card_key(page), None)
	_store_layouts(layouts)
	return get_page_cards(page)


@frappe.whitelist()
def reset_dashboard_layout():
	"""Put the dashboard cards and charts back to the app default."""
	_require_layout_write()
	layouts = _load_layouts()
	layouts.pop(DASHBOARD_KEY, None)
	_store_layouts(layouts)
	return {"reset": True}


@frappe.whitelist()
def reset_form_layout(doctype):
	"""Drop a saved layout so the form returns to its default fields."""
	_require_layout_write()
	layouts = _load_layouts()
	layouts.pop(doctype, None)
	_store_layouts(layouts)
	return get_form_layout(doctype)


@frappe.whitelist()
def search_link(doctype, txt="", limit=20):
	"""Link options for a DocType field. Results are that DocType's records."""
	_require_portal_access()
	if not doctype or not frappe.db.exists("DocType", doctype):
		return []
	if not frappe.has_permission(doctype, "read"):
		return []

	meta = frappe.get_meta(doctype)
	title = meta.get_title_field() or "name"
	fields = ["name"]
	if title != "name" and meta.has_field(title):
		fields.append(title)

	or_filters = None
	if txt:
		or_filters = [["name", "like", f"%{txt}%"]]
		if title != "name":
			or_filters.append([title, "like", f"%{txt}%"])

	rows = frappe.get_list(
		doctype,
		fields=fields,
		or_filters=or_filters,
		limit_page_length=cint_limit(limit),
		order_by="modified desc",
	)
	return [
		{"value": row.name, "label": row.get(title) or row.name, "description": row.name}
		for row in rows
	]


def cint_limit(limit):
	try:
		limit = int(limit)
	except (TypeError, ValueError):
		limit = 20
	return max(1, min(limit, 50))


def apply_doctype_fields(doc, values):
	"""Set only fields that exist on the document's DocType."""
	if not values:
		return
	if isinstance(values, str):
		values = json.loads(values)
	if not isinstance(values, dict):
		return

	meta = frappe.get_meta(doc.doctype)
	for fieldname, value in values.items():
		if fieldname in BLOCKED_FIELDS:
			continue
		if fieldname == "status" and doc.doctype == "Event Booking":
			continue
		df = meta.get_field(fieldname)
		if not df or df.fieldtype in LAYOUT_TYPES or df.fieldtype in ("Table", "Table MultiSelect"):
			continue
		if df.read_only and not df.get("is_custom_field"):
			continue
		if df.fieldtype == "Check":
			doc.set(fieldname, 1 if value in (1, "1", True, "true") else 0)
		elif value is None or value == "":
			continue
		else:
			doc.set(fieldname, value)


def child_row_values(row, child_doctype):
	"""Keep child-table keys that exist on the child DocType."""
	meta = frappe.get_meta(child_doctype)
	allowed = set(PORTAL_FIELDS.get(child_doctype) or ())
	out = {}
	for fieldname, value in (row or {}).items():
		df = meta.get_field(fieldname)
		if not df or df.fieldtype in LAYOUT_TYPES:
			continue
		if fieldname not in allowed and not df.get("is_custom_field"):
			continue
		out[fieldname] = value
	return out


def values_for_layout(doc, doctype=None):
	"""Read current values for every field the portal form shows."""
	doctype = doctype or doc.doctype
	sections = _flatten_sections(_materialize_tabs(doctype, _raw_tabs(doctype)))
	_meta_sections, tables = _walk(doctype)
	values = {}
	for section in sections:
		for column in section["columns"]:
			for field in column["fields"]:
				fieldname = field["fieldname"]
				if field["fieldtype"] == "Password":
					continue
				values[fieldname] = doc.get(fieldname)
	for table in tables:
		rows = []
		for child in doc.get(table["fieldname"]) or []:
			row = {}
			for field in table["fields"]:
				row[field["fieldname"]] = child.get(field["fieldname"])
			rows.append(row)
		values[table["fieldname"]] = rows
	return values
