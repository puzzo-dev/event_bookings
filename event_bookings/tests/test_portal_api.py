"""Portal API tests: Lead → Quotation → Booking."""

import unittest

import frappe
from frappe.utils import add_days, flt, today

from event_bookings.tests.compat import FrappeTestCase
from event_bookings.tests.fixtures import (
	ensure_test_customer_leaf_details,
	get_or_create_test_customer,
	get_or_create_test_event_type,
	get_or_create_test_item,
)

ERPNEXT_INSTALLED = "erpnext" in frappe.get_installed_apps()


@unittest.skipUnless(ERPNEXT_INSTALLED, "portal quotation flow requires ERPNext")
class TestPortalLeadQuoteBooking(FrappeTestCase):
	def setUp(self):
		ensure_test_customer_leaf_details()
		self.customer = get_or_create_test_customer()
		self.event_type = get_or_create_test_event_type("Wedding")
		self.bar_type = get_or_create_test_event_type("Mobile Bar")
		self.item = get_or_create_test_item("Portal Cocktail Package")
		self.hall_item = get_or_create_test_item("Portal Hall Package")
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def _company(self):
		return frappe.defaults.get_user_default("Company") or frappe.db.get_value(
			"Company", {}, "name", order_by="creation asc"
		)

	def _create_lead(self, lead_name="Portal Funnel Lead"):
		from event_bookings.portal.api import create_lead

		return create_lead(lead_name=lead_name)

	def _create_quotation(self, quotation_to="Customer", party_name=None, items=None, submit=1):
		from event_bookings.portal.api import create_quotation

		return create_quotation(
			quotation_to=quotation_to,
			party_name=party_name or self.customer,
			items=items
			or [{"item_code": self.hall_item, "qty": 1, "rate": 250000}],
			company=self._company(),
			submit=submit,
		)

	def _booking_fields(self, **kwargs):
		return {
			"event_name": kwargs.get("event_name", "Portal Wedding"),
			"event_type": kwargs.get("event_type", self.event_type),
			"event_date": kwargs.get("event_date", add_days(today(), 21)),
			"event_time": "18:00:00",
			"event_location": kwargs.get("event_location", "Garden Hall"),
			"guest_count": kwargs.get("guest_count", 120),
		}

	def test_create_lead(self):
		lead = self._create_lead("Portal Lead Alpha")
		self.assertTrue(lead["name"])
		self.assertEqual(lead["lead_name"], "Portal Lead Alpha")
		self.assertTrue(frappe.db.exists("Lead", lead["name"]))

	def test_create_quotation_for_customer(self):
		result = self._create_quotation()
		self.assertTrue(result["quotation"])
		self.assertEqual(result["quotation_to"], "Customer")
		self.assertEqual(result["party_name"], self.customer)
		self.assertEqual(result["docstatus"], 1)

	def test_create_quotation_for_lead(self):
		lead = self._create_lead("Portal Lead Quote")
		result = self._create_quotation(
			quotation_to="Lead",
			party_name=lead["name"],
			items=[{"item_code": self.item, "qty": 2, "rate": 15000}],
		)
		self.assertEqual(result["quotation_to"], "Lead")
		self.assertEqual(result["party_name"], lead["name"])

	def test_create_quotation_rejects_empty_lines(self):
		from event_bookings.portal.api import create_quotation

		with self.assertRaises(frappe.ValidationError):
			create_quotation(
				quotation_to="Customer",
				party_name=self.customer,
				items=[],
				company=self._company(),
				submit=1,
			)

	def test_save_booking_without_quotation_rejected(self):
		from event_bookings.portal.api import save_booking

		with self.assertRaises(frappe.ValidationError):
			save_booking(
				{
					"event_name": "No Quote Booking",
					"customer": self.customer,
					"event_type": self.event_type,
					"event_date": add_days(today(), 10),
					"event_time": "18:00:00",
					"event_location": "Hall",
					"company": self._company(),
				}
			)

	def test_make_quotation_from_booking_rejected(self):
		from event_bookings.portal.api import make_quotation

		with self.assertRaises(frappe.ValidationError):
			make_quotation("EVT-FAKE", items=[{"item_code": self.item, "qty": 1}], submit=1)

	def test_create_booking_from_quotation(self):
		from event_bookings.portal.api import create_booking_from_quotation

		qt = self._create_quotation()
		booking = create_booking_from_quotation(
			qt["quotation"],
			self._booking_fields(event_name="Portal Wedding From Quote"),
		)
		self.assertTrue(booking["name"].startswith("EVT-"))
		self.assertEqual(booking["quotation"], qt["quotation"])
		self.assertEqual(booking["customer"], self.customer)
		self.assertEqual(booking["status"], "Quoted")
		self.assertEqual(
			frappe.db.get_value("Quotation", qt["quotation"], "event_booking"),
			booking["name"],
		)

	def test_create_booking_from_lead_quotation(self):
		from event_bookings.portal.api import create_booking_from_quotation

		lead = self._create_lead("Portal Lead To Booking")
		qt = self._create_quotation(
			quotation_to="Lead",
			party_name=lead["name"],
			items=[
				{"item_code": self.item, "qty": 2, "rate": 15000},
				{"item_code": self.hall_item, "qty": 1, "rate": 5000},
			],
		)
		booking = create_booking_from_quotation(
			qt["quotation"],
			self._booking_fields(
				event_name="Portal Bar From Lead",
				event_type=self.bar_type,
				event_location="Rooftop",
			),
		)
		self.assertEqual(booking["event_type"], self.bar_type)
		self.assertEqual(booking["quotation"], qt["quotation"])
		self.assertTrue(booking["customer"])

	def test_quotation_currency_override_and_exchange_rate(self):
		from event_bookings.portal.api import create_quotation, get_exchange_rate

		company = self._company()
		company_currency = frappe.get_cached_value("Company", company, "default_currency")
		other = frappe.db.get_value(
			"Currency", {"enabled": 1, "name": ("!=", company_currency)}, "name"
		)
		if not other:
			self.skipTest("Need a second enabled Currency for FX override test")

		same = get_exchange_rate(company_currency, company_currency)
		self.assertEqual(flt(same["exchange_rate"]), 1)

		result = create_quotation(
			quotation_to="Customer",
			party_name=self.customer,
			items=[{"item_code": self.hall_item, "qty": 1, "rate": 1000}],
			company=company,
			currency=other,
			conversion_rate=1500,
			submit=1,
		)
		self.assertEqual(result["currency"], other)
		self.assertEqual(flt(result["conversion_rate"]), 1500)
		self.assertEqual(
			frappe.db.get_value("Quotation", result["quotation"], "currency"), other
		)
