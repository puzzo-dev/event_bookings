# Copyright (c) 2026, I-Varse Technologies NG and contributors
# License: MIT. See license.txt

"""Pull Google Business Profile reviews into Booking Review (idempotent on google_review_id)."""

from __future__ import annotations

import json

import frappe
from frappe import _
from frappe.utils import getdate, now_datetime


GOOGLE_REVIEWS_URL = "https://mybusiness.googleapis.com/v4/{location}/reviews"


def sync_google_reviews():
	"""Scheduled / manual sync. Failed calls leave existing reviews in place."""
	if not frappe.db.exists("DocType", "Booking Review"):
		return {"synced": 0, "updated": 0, "error": "Booking Review missing"}

	settings = frappe.get_single("Event Booking Settings")
	location = (settings.get("google_business_location_id") or "").strip()
	if not location:
		return {"synced": 0, "updated": 0, "skipped": True, "reason": "No location configured"}

	try:
		token = settings.get_password("google_business_profile_token")
	except Exception:
		token = None
	if not token:
		return {"synced": 0, "updated": 0, "skipped": True, "reason": "No token configured"}

	company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
		"Global Defaults", "default_company"
	)

	try:
		payload = _fetch_google_reviews(location, token)
	except Exception as exc:
		frappe.log_error(
			title="Google Business reviews sync failed",
			message=frappe.get_traceback(),
		)
		return {"synced": 0, "updated": 0, "error": str(exc)}

	created = 0
	updated = 0
	for review in payload:
		result = _upsert_google_review(review, company=company)
		if result == "created":
			created += 1
		elif result == "updated":
			updated += 1

	frappe.db.set_single_value(
		"Event Booking Settings", "google_reviews_last_synced", now_datetime()
	)
	return {"synced": created, "updated": updated, "total": created + updated}


def _fetch_google_reviews(location, token):
	"""Call Google Business Profile reviews.list. Returns a list of dicts.

	Each dict: google_review_id, reviewer_name, rating (1-5), review_text, review_date.
	"""
	import urllib.error
	import urllib.request

	url = GOOGLE_REVIEWS_URL.format(location=location.lstrip("/"))
	req = urllib.request.Request(
		url,
		headers={
			"Authorization": f"Bearer {token}",
			"Accept": "application/json",
		},
	)
	try:
		with urllib.request.urlopen(req, timeout=30) as resp:
			data = json.loads(resp.read().decode("utf-8"))
	except urllib.error.HTTPError as exc:
		body = exc.read().decode("utf-8", errors="replace")
		raise frappe.ValidationError(
			_("Google Business API error {0}: {1}").format(exc.code, body[:500])
		) from exc

	out = []
	for row in data.get("reviews") or []:
		rid = row.get("reviewId") or row.get("name")
		if not rid:
			continue
		star = row.get("starRating") or row.get("rating") or "THREE"
		rating = _star_to_int(star)
		comment = ""
		if isinstance(row.get("comment"), str):
			comment = row["comment"]
		elif isinstance(row.get("comment"), dict):
			comment = row["comment"].get("text") or ""
		reviewer = (row.get("reviewer") or {}).get("displayName") or "Google reviewer"
		create_time = row.get("createTime") or row.get("updateTime")
		out.append(
			{
				"google_review_id": rid,
				"reviewer_name": reviewer,
				"rating": rating,
				"review_text": comment,
				"review_date": getdate(create_time) if create_time else None,
			}
		)
	return out


def _star_to_int(star):
	mapping = {
		"ONE": 1,
		"TWO": 2,
		"THREE": 3,
		"FOUR": 4,
		"FIVE": 5,
		1: 1,
		2: 2,
		3: 3,
		4: 4,
		5: 5,
		"1": 1,
		"2": 2,
		"3": 3,
		"4": 4,
		"5": 5,
	}
	return mapping.get(star, 3)


def _upsert_google_review(review, company=None):
	"""Insert or update Booking Review by google_review_id. Returns created|updated|skipped."""
	google_id = review.get("google_review_id")
	if not google_id:
		return "skipped"

	existing = frappe.db.get_value("Booking Review", {"google_review_id": google_id}, "name")
	booking = _match_executed_booking(review.get("review_date"), company)

	values = {
		"reviewer_name": (review.get("reviewer_name") or "Google reviewer")[:140],
		"rating": str(int(review.get("rating") or 3)),
		"review_text": (review.get("review_text") or "")[:5000],
		"submitted_via": "Google Business Profile",
		"review_date": review.get("review_date"),
		"company": company,
	}
	if booking:
		values["event_booking"] = booking

	if existing:
		doc = frappe.get_doc("Booking Review", existing)
		for key, val in values.items():
			if val is not None:
				doc.set(key, val)
		# Keep manager-linked booking if already set and match found none
		if not booking and doc.event_booking:
			pass
		doc.save(ignore_permissions=True)
		return "updated"

	doc = frappe.get_doc(
		{
			"doctype": "Booking Review",
			"google_review_id": google_id,
			"review_status": "Submitted",
			"is_published": 0,
			**values,
		}
	)
	doc.insert(ignore_permissions=True)
	return "created"


def _match_executed_booking(review_date, company):
	"""If exactly one Executed booking on that date for the company, link it."""
	if not review_date or not company:
		return None
	names = frappe.get_all(
		"Event Booking",
		filters={
			"company": company,
			"status": "Executed",
			"event_date": getdate(review_date),
			"docstatus": ("<", 2),
		},
		pluck="name",
		limit=2,
	)
	if len(names) == 1:
		return names[0]
	return None


def upsert_google_review_for_tests(review, company=None):
	"""Test helper — skip HTTP, run upsert only."""
	return _upsert_google_review(review, company=company)
