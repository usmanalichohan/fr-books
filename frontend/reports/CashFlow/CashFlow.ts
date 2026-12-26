import { t } from 'fyo';
import { Action } from 'fyo/model/types';
import getCommonExportActions from 'reports/commonExporter';
import { Report } from 'reports/Report';
import { ColumnField, PhoneLayout, ReportCell } from 'reports/types';
import { Field, RawValue } from 'schemas/types';

export class CashFlow extends Report {
  static title = t`Cash Flow`;
  static reportName = 'cash-flow';
  static serverReportName = 'Books Cash Flow';
  static phoneLayout: PhoneLayout = {
    type: 'entries',
    date: 'section',
    title: 'section',
    amount: 'net_amount',
    meta: ['inflow', 'outflow'],
    chips: ['fromDate', 'toDate'],
  };

  usePagination = false;

  fromDate?: string;
  toDate?: string;

  async setDefaultFilters() {
    if (!this.toDate) {
      const { fromDate, toDate } = await this.getDefaultFilters();
      this.toDate = toDate as string;
      this.fromDate = fromDate as string;
    }
  }

  getCell(column: ColumnField, rawValue: RawValue | undefined): ReportCell {
    const cell = super.getCell(column, rawValue);
    if (column.fieldname === 'net_amount' && typeof rawValue === 'number' && rawValue !== 0) {
      cell.color = rawValue > 0 ? 'green' : 'red';
    }
    return cell;
  }

  getFilters(): Field[] {
    return [
      {
        fieldtype: 'Date',
        label: t`From Date`,
        placeholder: t`From Date`,
        fieldname: 'fromDate',
      },
      {
        fieldtype: 'Date',
        label: t`To Date`,
        placeholder: t`To Date`,
        fieldname: 'toDate',
      },
    ] as Field[];
  }

  getActions(): Action[] {
    return getCommonExportActions(this);
  }
}
