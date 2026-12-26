import { t } from 'fyo';
import { Action } from 'fyo/model/types';
import getCommonExportActions from 'reports/commonExporter';
import { Report } from 'reports/Report';
import { ColumnField, PhoneLayout, ReportCell } from 'reports/types';
import { Field, RawValue } from 'schemas/types';

export class PosShifts extends Report {
  static title = t`POS Shifts`;
  static reportName = 'pos-shifts';
  static serverReportName = 'Books POS Shifts';
  static phoneLayout: PhoneLayout = {
    type: 'entries',
    date: 'period_start_date',
    title: 'cashier',
    amount: 'closing_amount',
    meta: ['pos_profile', 'mode_of_payment', 'status'],
    balance: 'difference',
    chips: ['fromDate', 'toDate', 'cashier', 'posProfile', 'status'],
  };

  usePagination = true;

  fromDate?: string;
  toDate?: string;
  cashier?: string;
  posProfile?: string;
  status?: string = 'All';

  async setDefaultFilters() {
    if (!this.toDate) {
      const { fromDate, toDate } = await this.getDefaultFilters();
      this.toDate = toDate as string;
      this.fromDate = fromDate as string;
    }
  }

  getCell(column: ColumnField, rawValue: RawValue | undefined): ReportCell {
    const cell = super.getCell(column, rawValue);
    if (column.fieldname === 'difference' && typeof rawValue === 'number' && rawValue !== 0) {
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
        fieldtype: 'Data',
        label: t`Cashier`,
        placeholder: t`Cashier`,
        fieldname: 'cashier',
      },
      {
        fieldtype: 'Link',
        target: 'POSProfile',
        label: t`POS Profile`,
        placeholder: t`POS Profile`,
        fieldname: 'posProfile',
      },
      {
        fieldtype: 'Select',
        label: t`Status`,
        fieldname: 'status',
        options: [
          { label: t`All`, value: 'All' },
          { label: t`Open`, value: 'Open' },
          { label: t`Closed`, value: 'Closed' },
          { label: t`Draft`, value: 'Draft' },
        ],
      },
    ] as Field[];
  }

  getActions(): Action[] {
    return getCommonExportActions(this);
  }
}
