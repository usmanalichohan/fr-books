"""AR/AP Aging report bucketing unpaid submitted invoice balances as of a reference date."""

from collections import defaultdict
from datetime import date
from decimal import Decimal

import frappe
from frappe import _
from frappe.utils import getdate

from frappe_books.accounting.money import as_decimal, rounded


def get_columns(party_type: str = "Customer") -> list[dict]:
	link_doctype = "Books Supplier" if party_type == "Supplier" else "Books Customer"
	return [
		{"fieldname": "party", "label": _(party_type), "fieldtype": "Link", "options": link_doctype, "width": 200},
		{"fieldname": "current", "label": _("Current"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "bucket_1_30", "label": _("1–30 Days"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "bucket_31_60", "label": _("31–60 Days"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "bucket_61_90", "label": _("61–90 Days"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "bucket_90_plus", "label": _("90+ Days"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "total_outstanding", "label": _("Total Outstanding"), "fieldtype": "Currency", "width": 150},
	]


def aging_bucket(age_days: int) -> str:
	"""Map overdue day count (as_on_date - ref_date) into its aging bucket key."""
	if age_days <= 0:
		return "current"
	if age_days <= 30:
		return "bucket_1_30"
	if age_days <= 60:
		return "bucket_31_60"
	if age_days <= 90:
		return "bucket_61_90"
	return "bucket_90_plus"


def build_aging_rows(invoices, as_on_date: date, party_field: str = "customer") -> list[dict]:
	"""Pure builder bucketing submitted unpaid invoices so sum(buckets) == total_outstanding."""
	zero = Decimal(0)
	bucket_keys = ("current", "bucket_1_30", "bucket_31_60", "bucket_61_90", "bucket_90_plus")
	by_party: dict[str, dict[str, Decimal]] = defaultdict(lambda: {k: zero for k in bucket_keys})

	for inv in invoices:
		outstanding = rounded(as_decimal(inv.get("outstanding_amount")))
		if outstanding <= zero:
			continue
		party = inv.get(party_field) or _("Unknown")
		ref_date = inv.get("due_date") or inv.get("posting_date")
		if isinstance(ref_date, str):
			ref_date = date.fromisoformat(ref_date[:10])
		age_days = (as_on_date - ref_date).days if ref_date else 0
		key = aging_bucket(age_days)
		by_party[party][key] += outstanding

	rows: list[dict] = []
	for party, buckets in by_party.items():
		row: dict = {"party": party}
		total = zero
		for key in bucket_keys:
			val = rounded(buckets[key])
			row[key] = val
			total += val
		row["total_outstanding"] = rounded(total)
		rows.append(row)

	rows.sort(key=lambda r: r["total_outstanding"], reverse=True)
	return rows


def get_data(filters=None) -> list[dict]:
	filters = frappe._dict(filters or {})
	party_type = filters.get("party_type") or "Customer"
	as_on = getdate(filters.get("as_on_date"))
	is_supplier = party_type == "Supplier"
	doctype = "Books Purchase Invoice" if is_supplier else "Books Sales Invoice"
	party_field = "supplier" if is_supplier else "customer"

	conds = [
		["docstatus", "=", 1],
		["is_return", "=", 0],
		["outstanding_amount", ">", 0],
		["posting_date", "<=", as_on],
	]
	if filters.get("party"):
		conds.append([party_field, "=", filters.get("party")])

	invoices = frappe.get_all(
		doctype,
		filters=conds,
		fields=["name", party_field, "posting_date", "outstanding_amount"],
	)
	return build_aging_rows(invoices, as_on, party_field=party_field)
