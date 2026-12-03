# Copyright (c) 2026, I-Varse Technologies NG and contributors
# License: MIT. See license.txt

import frappe
from frappe import _
from frappe.utils import cint, get_system_timezone

no_cache = 1


def get_context(context):
	from event_bookings.api.permission import has_app_permission

	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=/events-portal"
		raise frappe.Redirect

	if not has_app_permission():
		frappe.throw(_("You do not have permission to access Events Management"), frappe.PermissionError)

	context.boot = get_boot()
	return context


@frappe.whitelist(methods=["POST"], allow_guest=True)
def get_context_for_dev():
	if not frappe.conf.developer_mode:
		frappe.throw(_("This method is only meant for developer mode"))
	return get_boot()


def get_boot():
	from event_bookings.portal.api import get_company_context

	user = frappe.session.user
	company_ctx = get_company_context()
	# Desk UI path: Frappe v15 = /app, v16+ = /desk
	major = (frappe.__version__ or "16").split(".", 1)[0]
	desk_base = "/app" if major == "15" else "/desk"

	return frappe._dict(
		{
			"frappe_version": frappe.__version__,
			"desk_base": desk_base,
			"default_route": "/events-portal",
			"site_name": frappe.local.site,
			"socketio_port": frappe.conf.socketio_port,
			"csrf_token": frappe.sessions.get_csrf_token(),
			"setup_complete": cint(frappe.get_system_settings("setup_complete")),
			"session_user": user,
			"user_fullname": frappe.get_value("User", user, "full_name") or user,
			"user_roles": frappe.get_roles(),
			"sysdefaults": frappe.defaults.get_defaults(),
			"company": company_ctx.get("company"),
			"currency": company_ctx.get("currency"),
			"companies": company_ctx.get("companies") or [],
			"timezone": {
				"system": get_system_timezone(),
				"user": frappe.db.get_value("User", user, "time_zone")
				or get_system_timezone(),
			},
		}
	)
