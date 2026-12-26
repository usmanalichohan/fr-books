from frappe_books.reports import daybook
from frappe_books.reports.filters import get_last_year_dates, validate_date_range


def execute(filters=None):
	validate_date_range(filters or {})
	return daybook.get_columns(), daybook.get_data(filters or {})


def get_default_filters():
	return get_last_year_dates()
