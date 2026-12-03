"""Portal sales / purchases: SO+SI(+PE), PO+PI(+PE); DN/PR later."""

import unittest

import frappe
from frappe.utils import add_days, cint, flt, today

from event_bookings.tests.compat import FrappeTestCase
from event_bookings.tests.fixtures import (
	ensure_test_customer_leaf_details,
	get_or_create_test_customer,
	get_or_create_test_event_type,
	get_or_create_test_item,
)

ERPNEXT_INSTALLED = "erpnext" in frappe.get_installed_apps()


def _company():
	return frappe.defaults.get_user_default("Company") or frappe.db.get_value(
		"Company", {}, "name", order_by="creation asc"
	)


def _mode_of_payment():
	return frappe.db.get_value("Mode of Payment", {}, "name", order_by="creation asc")


def _get_or_create_supplier(name="Portal Test Supplier"):
	if frappe.db.exists("Supplier", name):
		return name
	group = frappe.db.get_value("Supplier Group", {"is_group": 0}, "name") or frappe.db.get_value(
		"Supplier Group", {}, "name"
	)
	frappe.get_doc(
		{
			"doctype": "Supplier",
			"supplier_name": name,
			"supplier_group": group,
			"supplier_type": "Company",
		}
	).insert(ignore_permissions=True)
	return name


@unittest.skipUnless(ERPNEXT_INSTALLED, "portal commerce requires ERPNext")
class TestPortalCommerce(FrappeTestCase):
	def setUp(self):
		ensure_test_customer_leaf_details()
		self.customer = get_or_create_test_customer()
		self.event_type = get_or_create_test_event_type("Wedding")
		self.item = get_or_create_test_item("Portal Commerce Package")
		self.supplier = _get_or_create_supplier()
		self.mop = _mode_of_payment()
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def _quote_and_book(self):
		from event_bookings.portal.api import (
			create_booking_from_quotation,
			create_quotation,
		)

		qt = create_quotation(
			quotation_to="Customer",
			party_name=self.customer,
			items=[{"item_code": self.item, "qty": 1, "rate": 100000}],
			company=_company(),
			submit=1,
		)
		booking = create_booking_from_quotation(
			qt["quotation"],
			{
				"event_name": "Portal Commerce Wedding",
				"event_type": self.event_type,
				"event_date": add_days(today(), 30),
				"event_time": "18:00:00",
				"event_location": "Hall",
				"guest_count": 50,
			},
		)
		return qt, booking

	def test_sales_overview_has_all_status_cards(self):
		from event_bookings.portal.commerce import SALES_ORDER_STATUSES, get_sales_overview

		data = get_sales_overview(company=_company())
		titles = [c["title"] for c in data["cards"]]
		for status in SALES_ORDER_STATUSES:
			self.assertIn(status, titles)

	def test_post_sale_without_payment(self):
		from event_bookings.portal.commerce import post_sale

		_, booking = self._quote_and_book()
		result = post_sale(
			{
				"event_booking": booking["name"],
				"customer": self.customer,
				"company": _company(),
				"items": [{"item_code": self.item, "qty": 1, "rate": 100000}],
				"record_payment": 0,
				"client_token": "sale-no-pay-1",
			}
		)
		self.assertTrue(result["sales_order"])
		self.assertTrue(result["sales_invoice"])
		self.assertIsNone(result["payment_entry"])
		self.assertIsNone(result["delivery_note"])
		self.assertGreater(flt(result["outstanding_amount"]), 0)
		self.assertEqual(
			cint(frappe.db.get_value("Sales Invoice", result["sales_invoice"], "update_stock")),
			0,
		)

	def test_post_sale_partial_payment(self):
		from event_bookings.portal.commerce import post_sale

		if not self.mop:
			self.skipTest("No Mode of Payment")

		_, booking = self._quote_and_book()
		result = post_sale(
			{
				"event_booking": booking["name"],
				"customer": self.customer,
				"company": _company(),
				"items": [{"item_code": self.item, "qty": 1, "rate": 100000}],
				"record_payment": 1,
				"paid_amount": 25000,
				"mode_of_payment": self.mop,
				"reference_no": "TXN-PARTIAL-1",
				"client_token": "sale-partial-1",
			}
		)
		self.assertTrue(result["payment_entry"])
		self.assertAlmostEqual(
			flt(result["outstanding_amount"]),
			flt(result["grand_total"]) - 25000,
			places=0,
		)

	def test_post_sale_idempotent_token(self):
		from event_bookings.portal.commerce import post_sale

		_, booking = self._quote_and_book()
		payload = {
			"event_booking": booking["name"],
			"customer": self.customer,
			"company": _company(),
			"items": [{"item_code": self.item, "qty": 1, "rate": 50000}],
			"record_payment": 0,
			"client_token": "sale-idem-1",
		}
		first = post_sale(payload)
		second = post_sale(payload)
		self.assertEqual(first["sales_order"], second["sales_order"])
		self.assertEqual(first["sales_invoice"], second["sales_invoice"])

	def test_post_sale_rejects_cancelled_booking(self):
		from event_bookings.portal.commerce import post_sale

		_, booking = self._quote_and_book()
		frappe.db.set_value("Event Booking", booking["name"], "status", "Cancelled")
		with self.assertRaises(frappe.ValidationError):
			post_sale(
				{
					"event_booking": booking["name"],
					"customer": self.customer,
					"company": _company(),
					"items": [{"item_code": self.item, "qty": 1, "rate": 1000}],
					"record_payment": 0,
				}
			)

	def test_record_sale_payment_later(self):
		from event_bookings.portal.commerce import post_sale, record_sale_payment

		if not self.mop:
			self.skipTest("No Mode of Payment")

		_, booking = self._quote_and_book()
		sale = post_sale(
			{
				"event_booking": booking["name"],
				"customer": self.customer,
				"company": _company(),
				"items": [{"item_code": self.item, "qty": 1, "rate": 80000}],
				"record_payment": 0,
				"client_token": "sale-later-pay",
			}
		)
		pay = record_sale_payment(
			sale["sales_invoice"],
			paid_amount=30000,
			mode_of_payment=self.mop,
			reference_no="TXN-LATER-1",
		)
		self.assertTrue(pay["payment_entry"])
		self.assertAlmostEqual(
			flt(pay["outstanding_amount"]),
			flt(sale["grand_total"]) - 30000,
			places=0,
		)

	def test_purchases_overview_status_cards(self):
		from event_bookings.portal.commerce import (
			PURCHASE_ORDER_STATUSES,
			get_purchases_overview,
		)

		data = get_purchases_overview(company=_company())
		titles = [c["title"] for c in data["cards"]]
		for status in PURCHASE_ORDER_STATUSES:
			self.assertIn(status, titles)

	def test_post_purchase_without_payment(self):
		from event_bookings.portal.commerce import post_purchase

		# Ensure item is purchase-enabled
		frappe.db.set_value("Item", self.item, "is_purchase_item", 1)

		result = post_purchase(
			{
				"supplier": self.supplier,
				"company": _company(),
				"items": [{"item_code": self.item, "qty": 1, "rate": 40000}],
				"record_payment": 0,
				"client_token": "purchase-no-pay-1",
			}
		)
		self.assertTrue(result["purchase_order"])
		self.assertTrue(result["purchase_invoice"])
		self.assertIsNone(result["payment_entry"])
		self.assertIsNone(result["purchase_receipt"])
		self.assertGreater(flt(result["outstanding_amount"]), 0)
