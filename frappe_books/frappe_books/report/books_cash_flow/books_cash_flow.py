from frappe_books.reports import cash_flow
from frappe_books.reports.filters import get_last_year_dates, validate_date_range


def execute(filters=None):
	validate_date_range(filters or {})
	return cash_flow.get_columns(), cash_flow.get_data(filters or {})


def get_default_filters():
	return get_last_year_dates()
