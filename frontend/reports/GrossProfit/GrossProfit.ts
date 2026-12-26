import { t } from 'fyo';
import { Action } from 'fyo/model/types';
import getCommonExportActions from 'reports/commonExporter';
import { Report } from 'reports/Report';
import { ColumnField, PhoneLayout, ReportCell } from 'reports/types';
import { Field, RawValue } from 'schemas/types';

export class GrossProfitByItem extends Report {
  static title = t`Gross Profit by Item`;
  static reportName = 'gross-profit-by-item';
  static serverReportName = 'Books Gross Profit by Item';
  static phoneLayout: PhoneLayout = {
    type: 'entries',
    date: 'item_code',
    title: 'item_name',
    amount: 'net_revenue',
    meta: ['qty_sold', 'cogs', 'margin_pct'],
    balance: 'gross_profit',
    chips: ['fromDate', 'toDate', 'itemCode', 'posProfile', 'search'],
  };

  usePagination = true;

  fromDate?: string;
  toDate?: string;
  itemCode?: string;
  posProfile?: string;
  search?: string;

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
        target: 'Item',
        label: t`Item`,
        placeholder: t`Item`,
        fieldname: 'itemCode',
      },
      {
        fieldtype: 'Link',
        target: 'POSProfile',
        label: t`POS Profile`,
        placeholder: t`POS Profile`,
        fieldname: 'posProfile',
      },
      {
        fieldtype: 'Data',
        label: t`Search`,
        placeholder: t`Item code or name...`,
        fieldname: 'search',
      },
    ] as Field[];
  }

  getActions(): Action[] {
    return getCommonExportActions(this);
  }
}
