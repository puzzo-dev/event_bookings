"""Portal settings + Google review upsert tests."""

import unittest

import frappe
from frappe.utils import add_days, today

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


@unittest.skipUnless(ERPNEXT_INSTALLED, "requires ERPNext")
class TestPortalSettingsReviews(FrappeTestCase):
	def setUp(self):
		ensure_test_customer_leaf_details()
		self.customer = get_or_create_test_customer()
		self.event_type = get_or_create_test_event_type("Wedding")
		self.item = get_or_create_test_item("Portal Settings Item")
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def test_save_settings_tax_and_customer_group(self):
		from event_bookings.portal.settings import get_settings, save_settings

		group = frappe.db.get_value("Customer Group", {"is_group": 0}, "name")
		template = frappe.db.get_value(
			"Sales Taxes and Charges Template",
			{"company": _company()},
			"name",
		)
		if not template:
			self.skipTest("No Sales Taxes and Charges Template for company")

		result = save_settings(
			{
				"default_customer_group": group,
				"default_sales_taxes_and_charges_template": template,
			}
		)
		self.assertEqual(result["default_customer_group"], group)
		self.assertEqual(result["default_sales_taxes_and_charges_template"], template)
		# Token never echoed
		self.assertNotIn("google_business_profile_token", result)
		loaded = get_settings()
		self.assertEqual(loaded["default_sales_taxes_and_charges_template"], template)

	def test_google_review_upsert_idempotent(self):
		from event_bookings.utils.google_business_reviews import upsert_google_review_for_tests

		company = _company()
		payload = {
			"google_review_id": "g-review-portal-1",
			"reviewer_name": "Ada Google",
			"rating": 5,
			"review_text": "Great event space",
			"review_date": today(),
		}
		self.assertEqual(upsert_google_review_for_tests(payload, company=company), "created")
		self.assertEqual(upsert_google_review_for_tests(payload, company=company), "updated")

		names = frappe.get_all(
			"Booking Review",
			filters={"google_review_id": "g-review-portal-1"},
			pluck="name",
		)
		self.assertEqual(len(names), 1)
		doc = frappe.get_doc("Booking Review", names[0])
		self.assertEqual(doc.submitted_via, "Google Business Profile")
		self.assertEqual(doc.company, company)
		# No booking required for Google source
		self.assertFalse(doc.event_booking)

	def test_google_review_without_booking_saves(self):
		from event_bookings.utils.google_business_reviews import upsert_google_review_for_tests

		upsert_google_review_for_tests(
			{
				"google_review_id": "g-review-no-booking",
				"reviewer_name": "No Match",
				"rating": 4,
				"review_text": "Nice",
				"review_date": add_days(today(), -400),
			},
			company=_company(),
		)
		self.assertTrue(
			frappe.db.exists("Booking Review", {"google_review_id": "g-review-no-booking"})
		)

	def test_reviews_scoped_by_company(self):
		from event_bookings.portal.settings import get_reviews
		from event_bookings.utils.google_business_reviews import upsert_google_review_for_tests

		company = _company()
		other = frappe.db.get_value("Company", {"name": ("!=", company)}, "name")
		if not other:
			self.skipTest("Need a second Company for isolation test")

		upsert_google_review_for_tests(
			{
				"google_review_id": "g-review-co-a",
				"reviewer_name": "A",
				"rating": 5,
				"review_text": "A",
				"review_date": today(),
			},
			company=company,
		)
		upsert_google_review_for_tests(
			{
				"google_review_id": "g-review-co-b",
				"reviewer_name": "B",
				"rating": 3,
				"review_text": "B",
				"review_date": today(),
			},
			company=other,
		)

		mine = get_reviews(company=company)
		ids = {r.get("google_review_id") for r in mine["reviews"]}
		self.assertIn("g-review-co-a", ids)
		self.assertNotIn("g-review-co-b", ids)

	def test_set_review_status_approve(self):
		from event_bookings.event_bookings.doctype.booking_review.booking_review import (
			set_review_status,
		)
		from event_bookings.utils.google_business_reviews import upsert_google_review_for_tests

		upsert_google_review_for_tests(
			{
				"google_review_id": "g-review-approve",
				"reviewer_name": "Approvable",
				"rating": 5,
				"review_text": "Yes",
				"review_date": today(),
			},
			company=_company(),
		)
		name = frappe.db.get_value(
			"Booking Review", {"google_review_id": "g-review-approve"}, "name"
		)
		result = set_review_status(name, "Approved")
		self.assertEqual(result["review_status"], "Approved")
		self.assertEqual(result["is_published"], 1)
