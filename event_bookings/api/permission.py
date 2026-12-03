import frappe

# Roles that may see the Events Management apps tile and open /events-portal.
APP_ROLES = {
	"System Manager",
	"Event Manager",
	"Event Assistant",
	"Sales Manager",
	"Sales User",
	"Accounts User",
}


def has_app_permission():
	"""Return True if the current user can see Events Management / open /events-portal."""
	return bool(set(frappe.get_roles()).intersection(APP_ROLES))
