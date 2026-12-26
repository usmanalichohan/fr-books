"""Standalone direct Cash Flow Statement report over Cash/Bank GL entries."""

from decimal import Decimal

import frappe
from frappe import _
from frappe.utils import getdate

from frappe_books.accounting.money import as_decimal, rounded
from frappe_books.reports.periods import get_fiscal_year


def get_columns() -> list[dict]:
	return [
		{"fieldname": "section", "label": _("Cash Flow Section"), "fieldtype": "Data", "width": 240},
		{"fieldname": "inflow", "label": _("Cash In"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "outflow", "label": _("Cash Out"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "net_amount", "label": _("Net Cash Flow"), "fieldtype": "Currency", "width": 150},
	]


def build_cash_flow_rows(opening_balance, entries) -> list[dict]:
	"""Pure builder ensuring opening_balance + sum(operating/investing/financing) == closing_balance."""
	zero = Decimal(0)
	buckets = {
		"Operating": [zero, zero],
		"Investing": [zero, zero],
		"Financing": [zero, zero],
	}
	for entry in entries:
		category = entry.get("category") or "Operating"
		if category not in buckets:
			category = "Operating"
		debit = max(zero, as_decimal(entry.get("debit")))
		credit = max(zero, as_decimal(entry.get("credit")))
		buckets[category][0] += debit
		buckets[category][1] += credit

	opening = rounded(as_decimal(opening_balance))
	rows: list[dict] = [
		{
			"section": _("Opening Cash & Bank"),
			"inflow": None,
			"outflow": None,
			"net_amount": opening,
		}
	]
	net_change = zero
	for category in ("Operating", "Investing", "Financing"):
		inflow = rounded(buckets[category][0])
		outflow = rounded(buckets[category][1])
		net = rounded(inflow - outflow)
		net_change += net
		rows.append(
			{
				"section": _(f"{category} Activities"),
				"inflow": inflow,
				"outflow": outflow,
				"net_amount": net,
			}
		)

	net_change = rounded(net_change)
	closing = rounded(opening + net_change)
	rows.append(
		{
			"section": _("Net Change in Cash"),
			"inflow": None,
			"outflow": None,
			"net_amount": net_change,
		}
	)
	rows.append(
		{
			"section": _("Closing Cash & Bank"),
			"inflow": None,
			"outflow": None,
			"net_amount": closing,
		}
	)
	return rows


def get_data(filters=None) -> list[dict]:
	filters = frappe._dict(filters or {})
	default_start, default_end = get_fiscal_year()
	from_date = getdate(filters.get("from_date") or default_start)
	to_date = getdate(filters.get("to_date") or default_end)

	cash_accounts = frappe.get_all(
		"Books Account",
		filters={"account_type": ["in", ["Cash", "Bank"]], "is_group": 0},
		pluck="name",
	)
	if not cash_accounts:
		return build_cash_flow_rows(Decimal(0), [])

	opening_rows = frappe.get_all(
		"Books GL Entry",
		filters={"account": ["in", cash_accounts], "posting_date": ["<", from_date], "is_cancelled": 0},
		fields=["debit", "credit"],
	)
	opening = sum((as_decimal(r.get("debit")) - as_decimal(r.get("credit")) for r in opening_rows), Decimal(0))

	period_rows = frappe.get_all(
		"Books GL Entry",
		filters={
			"account": ["in", cash_accounts],
			"posting_date": ["between", [from_date, to_date]],
			"is_cancelled": 0,
		},
		fields=["debit", "credit", "voucher_type"],
	)
	for row in period_rows:
		row["category"] = "Operating"
	return build_cash_flow_rows(opening, period_rows)
