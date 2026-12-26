"""POS Sales Summary report grouped by POS Profile with exact return netting and FIFO COGS."""

from collections import defaultdict
from decimal import Decimal

import frappe
from frappe import _

from frappe_books.accounting.money import as_decimal, rounded
from frappe_books.reports.filters import datetime_conditions
from frappe_books.reports.stock import shows_stock_values

VALUE_COLUMNS = {"cogs", "gross_profit", "margin_pct"}


def get_columns() -> list[dict]:
	columns = [
		{"fieldname": "pos_profile", "label": _("POS Profile"), "fieldtype": "Link", "options": "Books POS Profile", "width": 160},
		{"fieldname": "invoices", "label": _("Invoices"), "fieldtype": "Int", "width": 90},
		{"fieldname": "gross_sales", "label": _("Gross Sales"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "discounts", "label": _("Discounts"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "returns", "label": _("Returns"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "net_sales", "label": _("Net Sales"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "taxes", "label": _("Taxes"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "collected", "label": _("Collected"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "cogs", "label": _("COGS (FIFO)"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "gross_profit", "label": _("Gross Profit"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "margin_pct", "label": _("Margin %"), "fieldtype": "Percent", "width": 100},
	]
	if not shows_stock_values():
		return [col for col in columns if col["fieldname"] not in VALUE_COLUMNS]
	return columns


def build_pos_summary_rows(invoices, cogs_by_profile, show_values: bool = True) -> list[dict]:
	"""Pure builder summarizing POS invoices by pos_profile, netting is_return=1 credit notes."""
	zero = Decimal(0)
	buckets: dict[str, dict] = defaultdict(
		lambda: {
			"invoices": 0,
			"gross_sales": zero,
			"discounts": zero,
			"returns": zero,
			"net_sales": zero,
			"taxes": zero,
			"collected": zero,
		}
	)

	for inv in invoices:
		profile = inv.get("pos_profile") or _("Unassigned")
		bucket = buckets[profile]
		is_return = bool(inv.get("is_return"))
		grand = abs(as_decimal(inv.get("base_grand_total") or inv.get("grand_total")))
		outstanding = abs(as_decimal(inv.get("outstanding_amount")))
		net = abs(as_decimal(inv.get("net_total")))
		tax = abs(as_decimal(inv.get("total_taxes_and_charges")))
		disc = abs(as_decimal(inv.get("additional_discount_amount"))) + abs(as_decimal(inv.get("discount_after_tax_amount")))
		paid = max(zero, grand - outstanding)

		if is_return:
			bucket["returns"] += grand
			bucket["net_sales"] -= net
			bucket["taxes"] -= tax
			bucket["collected"] -= paid
		else:
			bucket["invoices"] += 1
			bucket["gross_sales"] += grand + disc
			bucket["discounts"] += disc
			bucket["net_sales"] += net
			bucket["taxes"] += tax
			bucket["collected"] += paid

	rows: list[dict] = []
	for profile, data in sorted(buckets.items()):
		net_sales = rounded(data["net_sales"])
		row = {
			"pos_profile": profile,
			"invoices": data["invoices"],
			"gross_sales": rounded(data["gross_sales"]),
			"discounts": rounded(data["discounts"]),
			"returns": rounded(data["returns"]),
			"net_sales": net_sales,
			"taxes": rounded(data["taxes"]),
			"collected": rounded(data["collected"]),
		}
		if show_values:
			cogs = rounded(as_decimal(cogs_by_profile.get(profile)))
			gross_profit = rounded(net_sales - cogs)
			margin_pct = rounded((gross_profit / net_sales) * Decimal(100)) if net_sales > 0 else zero
			row["cogs"] = cogs
			row["gross_profit"] = gross_profit
			row["margin_pct"] = margin_pct
		rows.append(row)
	return rows


def get_data(filters=None) -> list[dict]:
	filters = frappe._dict(filters or {})
	conds = [["docstatus", "=", 1], ["is_pos", "=", 1]]
	if filters.get("from_date"):
		conds.append(["posting_date", ">=", filters.get("from_date")])
	if filters.get("to_date"):
		conds.append(["posting_date", "<=", filters.get("to_date")])
	if filters.get("pos_profile"):
		conds.append(["pos_profile", "=", filters.get("pos_profile")])

	invoices = frappe.get_all(
		"Books Sales Invoice",
		filters=conds,
		fields=[
			"name",
			"pos_profile",
			"is_return",
			"base_grand_total",
			"grand_total",
			"net_total",
			"total_taxes_and_charges",
			"additional_discount_amount",
			"discount_after_tax_amount",
			"outstanding_amount",
		],
	)
	if not invoices:
		return []

	show_values = shows_stock_values()
	cogs_by_profile: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
	if show_values:
		profile_by_inv = {inv["name"]: (inv.get("pos_profile") or _("Unassigned")) for inv in invoices}
		sle_conds = [
			["voucher_type", "=", "Books Sales Invoice"],
			["voucher_no", "in", list(profile_by_inv.keys())],
		]
		sle_conds.extend(datetime_conditions("posting_datetime", filters.get("from_date"), filters.get("to_date")))
		for sle in frappe.get_all(
			"Books Stock Ledger Entry",
			filters=sle_conds,
			fields=["voucher_no", "stock_value_difference"],
		):
			profile = profile_by_inv.get(sle["voucher_no"])
			if profile is not None:
				cogs_by_profile[profile] += -as_decimal(sle.get("stock_value_difference"))

	return build_pos_summary_rows(invoices, cogs_by_profile, show_values=show_values)
