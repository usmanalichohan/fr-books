"""Cashier Shifts & Variance report over Books POS Opening and Closing Entries."""

import frappe
from frappe import _

from frappe_books.accounting.money import as_decimal, rounded
from frappe_books.reports.filters import datetime_conditions


def get_columns() -> list[dict]:
	return [
		{"fieldname": "opening_entry", "label": _("Opening Entry"), "fieldtype": "Link", "options": "Books POS Opening Entry", "width": 160},
		{"fieldname": "closing_entry", "label": _("Closing Entry"), "fieldtype": "Link", "options": "Books POS Closing Entry", "width": 160},
		{"fieldname": "period_start_date", "label": _("Opened At"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "period_end_date", "label": _("Closed At"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "cashier", "label": _("Cashier"), "fieldtype": "Link", "options": "User", "width": 160},
		{"fieldname": "pos_profile", "label": _("POS Profile"), "fieldtype": "Link", "options": "Books POS Profile", "width": 140},
		{"fieldname": "mode_of_payment", "label": _("Mode of Payment"), "fieldtype": "Link", "options": "Books Mode of Payment", "width": 140},
		{"fieldname": "opening_amount", "label": _("Opening Amount"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "expected_amount", "label": _("Expected Amount"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "closing_amount", "label": _("Closing Amount"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "difference", "label": _("Variance"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 100},
	]


def build_shift_rows(openings, closings_by_opening, details_by_closing, opening_details_by_entry) -> list[dict]:
	"""Pure builder combining POS opening/closing entries and reconciliation rows."""
	rows: list[dict] = []
	for opening in openings:
		closing = closings_by_opening.get(opening["name"])
		if closing:
			reconciliations = details_by_closing.get(closing["name"]) or []
			for detail in reconciliations:
				opening_amt = rounded(as_decimal(detail.get("opening_amount")))
				expected_amt = rounded(as_decimal(detail.get("expected_amount")))
				closing_amt = rounded(as_decimal(detail.get("closing_amount")))
				difference = rounded(as_decimal(detail.get("difference", closing_amt - expected_amt)))
				rows.append(
					{
						"opening_entry": opening["name"],
						"closing_entry": closing["name"],
						"period_start_date": opening.get("period_start_date"),
						"period_end_date": closing.get("period_end_date"),
						"cashier": closing.get("cashier") or opening.get("owner"),
						"pos_profile": closing.get("pos_profile") or opening.get("pos_profile"),
						"mode_of_payment": detail.get("mode_of_payment"),
						"opening_amount": opening_amt,
						"expected_amount": expected_amt,
						"closing_amount": closing_amt,
						"difference": difference,
						"status": opening.get("status") or "Closed",
					}
				)
			continue

		open_details = opening_details_by_entry.get(opening["name"]) or [{}]
		for detail in open_details:
			opening_amt = rounded(as_decimal(detail.get("opening_amount")))
			rows.append(
				{
					"opening_entry": opening["name"],
					"closing_entry": None,
					"period_start_date": opening.get("period_start_date"),
					"period_end_date": None,
					"cashier": opening.get("owner"),
					"pos_profile": opening.get("pos_profile"),
					"mode_of_payment": detail.get("mode_of_payment"),
					"opening_amount": opening_amt,
					"expected_amount": None,
					"closing_amount": None,
					"difference": None,
					"status": opening.get("status") or "Open",
				}
			)
	return rows


def get_data(filters=None) -> list[dict]:
	filters = frappe._dict(filters or {})
	conditions = [["docstatus", "<", 2]]
	conditions.extend(datetime_conditions("period_start_date", filters.get("from_date"), filters.get("to_date")))
	if filters.get("cashier"):
		conditions.append(["owner", "=", filters.get("cashier")])
	if filters.get("pos_profile"):
		conditions.append(["pos_profile", "=", filters.get("pos_profile")])
	if filters.get("status") and filters.get("status") != "All":
		conditions.append(["status", "=", filters.get("status")])

	openings = frappe.get_all(
		"Books POS Opening Entry",
		filters=conditions,
		fields=["name", "period_start_date", "status", "pos_profile", "owner"],
		order_by="period_start_date desc",
	)
	if not openings:
		return []

	opening_names = [o["name"] for o in openings]
	closings = frappe.get_all(
		"Books POS Closing Entry",
		filters={"pos_opening_entry": ["in", opening_names], "docstatus": ["<", 2]},
		fields=["name", "pos_opening_entry", "period_end_date", "cashier", "pos_profile"],
		order_by="period_end_date desc",
	)
	closings_by_opening = {}
	for closing in closings:
		closings_by_opening.setdefault(closing["pos_opening_entry"], closing)

	details_by_closing: dict[str, list[dict]] = {}
	if closings:
		closing_names = [c["name"] for c in closings]
		closing_details = frappe.get_all(
			"Books POS Closing Entry Detail",
			filters={"parent": ["in", closing_names], "parenttype": "Books POS Closing Entry"},
			fields=["parent", "mode_of_payment", "opening_amount", "expected_amount", "closing_amount", "difference"],
			order_by="idx asc",
		)
		for detail in closing_details:
			details_by_closing.setdefault(detail["parent"], []).append(detail)

	opening_details = frappe.get_all(
		"Books POS Opening Entry Detail",
		filters={"parent": ["in", opening_names], "parenttype": "Books POS Opening Entry"},
		fields=["parent", "mode_of_payment", "opening_amount"],
		order_by="idx asc",
	)
	opening_details_by_entry: dict[str, list[dict]] = {}
	for detail in opening_details:
		opening_details_by_entry.setdefault(detail["parent"], []).append(detail)

	return build_shift_rows(openings, closings_by_opening, details_by_closing, opening_details_by_entry)
