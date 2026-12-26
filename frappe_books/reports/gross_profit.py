"""Gross Profit by Item report using net sales revenue and exact FIFO stock ledger COGS."""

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
		{"fieldname": "item_code", "label": _("Item"), "fieldtype": "Link", "options": "Books Item", "width": 160},
		{"fieldname": "item_name", "label": _("Item Name"), "fieldtype": "Data", "width": 200},
		{"fieldname": "qty_sold", "label": _("Net Qty Sold"), "fieldtype": "Float", "width": 120},
		{"fieldname": "net_revenue", "label": _("Net Revenue"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "cogs", "label": _("COGS (FIFO)"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "gross_profit", "label": _("Gross Profit"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "margin_pct", "label": _("Margin %"), "fieldtype": "Percent", "width": 110},
	]
	if not shows_stock_values():
		return [col for col in columns if col["fieldname"] not in VALUE_COLUMNS]
	return columns


def build_gross_profit_rows(invoice_items, cogs_by_item, show_values: bool = True, search: str | None = None) -> list[dict]:
	"""Pure builder combining sales invoice items (net of returns) with FIFO COGS per item."""
	buckets: dict[str, dict] = defaultdict(
		lambda: {"item_name": "", "qty_sold": Decimal(0), "net_revenue": Decimal(0)}
	)
	for row in invoice_items:
		item_code = row.get("item_code")
		if not item_code:
			continue
		sign = Decimal(-1) if row.get("is_return") else Decimal(1)
		qty = abs(as_decimal(row.get("stock_qty") or row.get("qty")))
		revenue = abs(as_decimal(row.get("net_amount") or row.get("amount")))
		bucket = buckets[item_code]
		if not bucket["item_name"] and row.get("item_name"):
			bucket["item_name"] = row["item_name"]
		bucket["qty_sold"] += sign * qty
		bucket["net_revenue"] += sign * revenue

	needle = (search or "").strip().lower()
	result: list[dict] = []
	for item_code, data in buckets.items():
		if needle and needle not in item_code.lower() and needle not in data["item_name"].lower():
			continue
		net_revenue = rounded(data["net_revenue"])
		entry = {
			"item_code": item_code,
			"item_name": data["item_name"],
			"qty_sold": data["qty_sold"],
			"net_revenue": net_revenue,
		}
		if show_values:
			cogs = rounded(as_decimal(cogs_by_item.get(item_code)))
			gross_profit = rounded(net_revenue - cogs)
			margin_pct = (
				rounded((gross_profit / net_revenue) * Decimal(100))
				if net_revenue > 0
				else Decimal(0)
			)
			entry["cogs"] = cogs
			entry["gross_profit"] = gross_profit
			entry["margin_pct"] = margin_pct
		result.append(entry)

	result.sort(key=lambda r: r["gross_profit"] if show_values else r["net_revenue"], reverse=True)
	return result


def get_data(filters=None) -> list[dict]:
	filters = frappe._dict(filters or {})
	inv_conds = [["docstatus", "=", 1]]
	if filters.get("from_date"):
		inv_conds.append(["posting_date", ">=", filters.get("from_date")])
	if filters.get("to_date"):
		inv_conds.append(["posting_date", "<=", filters.get("to_date")])
	if filters.get("pos_profile"):
		inv_conds.append(["pos_profile", "=", filters.get("pos_profile")])

	invoices = frappe.get_all("Books Sales Invoice", filters=inv_conds, fields=["name", "is_return"])
	if not invoices:
		return []

	return_map = {inv["name"]: bool(inv["is_return"]) for inv in invoices}
	inv_names = list(return_map.keys())
	item_filters: dict = {"parent": ["in", inv_names], "parenttype": "Books Sales Invoice"}
	if filters.get("item_code"):
		item_filters["item_code"] = filters.get("item_code")

	items = frappe.get_all(
		"Books Sales Invoice Item",
		filters=item_filters,
		fields=["parent", "item_code", "item_name", "qty", "stock_qty", "net_amount", "amount"],
	)
	for item in items:
		item["is_return"] = return_map.get(item["parent"], False)

	show_values = shows_stock_values()
	cogs_by_item: dict[str, Decimal] = defaultdict(lambda: Decimal(0))
	if show_values:
		sle_conds = [
			["voucher_type", "=", "Books Sales Invoice"],
			["voucher_no", "in", inv_names],
		]
		sle_conds.extend(datetime_conditions("posting_datetime", filters.get("from_date"), filters.get("to_date")))
		if filters.get("item_code"):
			sle_conds.append(["item_code", "=", filters.get("item_code")])
		sle_rows = frappe.get_all(
			"Books Stock Ledger Entry",
			filters=sle_conds,
			fields=["item_code", "stock_value_difference"],
		)
		for sle in sle_rows:
			# Outgoing sales SLE rows are negative stock_value_difference; negate to express positive COGS.
			cogs_by_item[sle["item_code"]] += -as_decimal(sle.get("stock_value_difference"))

	return build_gross_profit_rows(items, cogs_by_item, show_values=show_values, search=filters.get("search"))
