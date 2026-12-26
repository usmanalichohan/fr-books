from frappe_books.reports import pos_summary
from frappe_books.reports.filters import get_last_year_dates, validate_date_range


def execute(filters=None):
	validate_date_range(filters or {})
	return pos_summary.get_columns(), pos_summary.get_data(filters or {})


def get_default_filters():
	return get_last_year_dates()
