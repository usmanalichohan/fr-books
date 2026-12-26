from frappe.utils import getdate

from frappe_books.reports import aging


def execute(filters=None):
	filters = filters or {}
	party_type = filters.get("party_type") or "Customer"
	return aging.get_columns(party_type), aging.get_data(filters)


def get_default_filters():
	return {"party_type": "Customer", "as_on_date": getdate()}
