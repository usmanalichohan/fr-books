from frappe_books.reports import gross_profit
from frappe_books.reports.filters import get_last_year_dates, validate_date_range


def execute(filters=None):
	validate_date_range(filters or {})
	return gross_profit.get_columns(), gross_profit.get_data(filters or {})


def get_default_filters():
	return get_last_year_dates()
