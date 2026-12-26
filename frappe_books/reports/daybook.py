"""Daybook report: chronological inflows and outflows across invoices, returns, payments, and journals."""

from decimal import Decimal

import frappe
from frappe import _

from frappe_books.accounting.money import as_decimal, rounded


def get_columns() -> list[dict]:
	return [
		{"fieldname": "posting_date", "label": _("Date"), "fieldtype": "Date", "width": 110},
		{"fieldname": "entry_type", "label": _("Type"), "fieldtype": "Data", "width": 130},
		{"fieldname": "voucher_type", "label": _("Ref Type"), "fieldtype": "Data", "width": 150},
		{"fieldname": "voucher_no", "label": _("Reference"), "fieldtype": "Data", "width": 150},
		{"fieldname": "party", "label": _("Party / Title"), "fieldtype": "Data", "width": 200},
		{"fieldname": "mode_of_payment", "label": _("Payment Mode"), "fieldtype": "Data", "width": 130},
		{"fieldname": "cash_in", "label": _("Cash In"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "cash_out", "label": _("Cash Out"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "total_amount", "label": _("Total Amount"), "fieldtype": "Currency", "width": 140},
	]


def build_daybook_rows(
	sales_invoices,
	purchase_invoices,
	payments,
	journals,
	entry_type_filter: str | None = None,
	search: str | None = None,
) -> list[dict]:
	"""Pure builder combining sales (incl. returns), purchases (incl. returns), payments, and journals."""
	rows: list[dict] = []
	zero = Decimal(0)

	for inv in sales_invoices:
		total = rounded(as_decimal(inv.get("base_grand_total") or inv.get("grand_total")))
		outstanding = rounded(as_decimal(inv.get("outstanding_amount")))
		paid = max(zero, rounded(total - outstanding)) if total >= zero else max(zero, rounded(abs(total) - abs(outstanding)))
		is_return = bool(inv.get("is_return"))
		rows.append(
			{
				"posting_date": inv.get("posting_date"),
				"entry_type": "Sale Return" if is_return else "Sale",
				"voucher_type": "Books Sales Invoice",
				"voucher_no": inv.get("name"),
				"party": f"{inv.get('customer') or ''} (Return)" if is_return else (inv.get("customer") or ""),
				"mode_of_payment": inv.get("pos_profile") or "",
				"cash_in": zero if is_return else paid,
				"cash_out": paid if is_return else zero,
				"total_amount": -abs(total) if is_return else total,
			}
		)

	for inv in purchase_invoices:
		total = rounded(as_decimal(inv.get("base_grand_total") or inv.get("grand_total")))
		outstanding = rounded(as_decimal(inv.get("outstanding_amount")))
		paid = max(zero, rounded(total - outstanding)) if total >= zero else max(zero, rounded(abs(total) - abs(outstanding)))
		is_return = bool(inv.get("is_return"))
		rows.append(
			{
				"posting_date": inv.get("posting_date"),
				"entry_type": "Purchase Return" if is_return else "Purchase",
				"voucher_type": "Books Purchase Invoice",
				"voucher_no": inv.get("name"),
				"party": f"{inv.get('supplier') or ''} (Return)" if is_return else (inv.get("supplier") or ""),
				"mode_of_payment": "",
				"cash_in": paid if is_return else zero,
				"cash_out": zero if is_return else paid,
				"total_amount": -abs(total) if is_return else total,
			}
		)

	for pay in payments:
		# Skip POS shift-counted auto payments already represented on POS invoices.
		if pay.get("pos_closing_entry"):
			continue
		payment_type = pay.get("payment_type") or ""
		paid_amount = rounded(as_decimal(pay.get("paid_amount")))
		received_amount = rounded(as_decimal(pay.get("received_amount") or paid_amount))
		if payment_type == "Receive":
			entry_type, cash_in, cash_out, total = "Payment In", received_amount, zero, received_amount
		elif payment_type == "Pay":
			entry_type, cash_in, cash_out, total = "Payment Out", zero, paid_amount, paid_amount
		else:
			entry_type, cash_in, cash_out, total = "Transfer", received_amount, paid_amount, paid_amount
		rows.append(
			{
				"posting_date": pay.get("posting_date"),
				"entry_type": entry_type,
				"voucher_type": "Books Payment Entry",
				"voucher_no": pay.get("name"),
				"party": pay.get("party") or pay.get("reference_no") or "",
				"mode_of_payment": pay.get("mode_of_payment") or "",
				"cash_in": cash_in,
				"cash_out": cash_out,
				"total_amount": total,
			}
		)

	for je in journals:
		amount = rounded(as_decimal(je.get("total_debit") or je.get("total_credit")))
		rows.append(
			{
				"posting_date": je.get("posting_date"),
				"entry_type": "Journal",
				"voucher_type": "Books Journal Entry",
				"voucher_no": je.get("name"),
				"party": je.get("user_remark") or je.get("entry_type") or "",
				"mode_of_payment": je.get("entry_type") or "",
				"cash_in": zero,
				"cash_out": zero,
				"total_amount": amount,
			}
		)

	if entry_type_filter and entry_type_filter != "All":
		rows = [row for row in rows if row["entry_type"] == entry_type_filter]

	if search:
		needle = search.strip().lower()
		if needle:
			rows = [
				row
				for row in rows
				if needle in str(row.get("voucher_no") or "").lower()
				or needle in str(row.get("party") or "").lower()
				or needle in str(row.get("entry_type") or "").lower()
			]

	rows.sort(key=lambda r: (str(r.get("posting_date") or ""), str(r.get("voucher_no") or "")), reverse=True)
	return rows


def _date_filters(filters) -> list:
	conds = [["docstatus", "=", 1]]
	if filters.get("from_date"):
		conds.append(["posting_date", ">=", filters.get("from_date")])
	if filters.get("to_date"):
		conds.append(["posting_date", "<=", filters.get("to_date")])
	return conds


def get_data(filters=None) -> list[dict]:
	filters = frappe._dict(filters or {})
	date_conds = _date_filters(filters)

	sales_invoices = frappe.get_all(
		"Books Sales Invoice",
		filters=date_conds,
		fields=["name", "posting_date", "customer", "is_return", "base_grand_total", "grand_total", "outstanding_amount", "pos_profile"],
	)
	purchase_invoices = frappe.get_all(
		"Books Purchase Invoice",
		filters=date_conds,
		fields=["name", "posting_date", "supplier", "is_return", "base_grand_total", "grand_total", "outstanding_amount"],
	)
	payments = frappe.get_all(
		"Books Payment Entry",
		filters=date_conds,
		fields=["name", "posting_date", "payment_type", "party", "mode_of_payment", "paid_amount", "received_amount", "reference_no", "pos_closing_entry"],
	)
	journals = frappe.get_all(
		"Books Journal Entry",
		filters=date_conds,
		fields=["name", "posting_date", "entry_type", "user_remark", "total_debit", "total_credit"],
	)

	return build_daybook_rows(
		sales_invoices,
		purchase_invoices,
		payments,
		journals,
		entry_type_filter=filters.get("entry_type"),
		search=filters.get("search"),
	)
