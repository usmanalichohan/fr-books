import { t } from 'fyo';
import { Action } from 'fyo/model/types';
import getCommonExportActions from 'reports/commonExporter';
import { Report } from 'reports/Report';
import { ColumnField, PhoneLayout, ReportCell } from 'reports/types';
import { Field, RawValue } from 'schemas/types';

export class PosSummary extends Report {
  static title = t`POS Summary`;
  static reportName = 'pos-summary';
  static serverReportName = 'Books POS Summary';
  static phoneLayout: PhoneLayout = {
    type: 'entries',
    date: 'pos_profile',
    title: 'pos_profile',
    amount: 'net_sales',
    meta: ['invoices', 'discounts', 'returns', 'margin_pct'],
    balance: 'collected',
    chips: ['fromDate', 'toDate', 'posProfile'],
  };

  usePagination = true;

  fromDate?: string;
  toDate?: string;
  posProfile?: string;

  async setDefaultFilters() {
    if (!this.toDate) {
      const { fromDate, toDate } = await this.getDefaultFilters();
      this.toDate = toDate as string;
      this.fromDate = fromDate as string;
    }
  }

  getCell(column: ColumnField, rawValue: RawValue | undefined): ReportCell {
    const cell = super.getCell(column, rawValue);
    if (column.fieldname === 'gross_profit' && typeof rawValue === 'number' && rawValue !== 0) {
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
      {
        fieldtype: 'Link',
        target: 'POSProfile',
        label: t`POS Profile`,
        placeholder: t`POS Profile`,
        fieldname: 'posProfile',
      },
    ] as Field[];
  }

  getActions(): Action[] {
    return getCommonExportActions(this);
  }
}
