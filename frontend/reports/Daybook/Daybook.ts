import { t } from 'fyo';
import { Action } from 'fyo/model/types';
import getCommonExportActions from 'reports/commonExporter';
import { Report } from 'reports/Report';
import { PhoneLayout } from 'reports/types';
import { Field } from 'schemas/types';

export class Daybook extends Report {
  static title = t`Daybook`;
  static reportName = 'daybook';
  static serverReportName = 'Books Daybook';
  static phoneLayout: PhoneLayout = {
    type: 'entries',
    date: 'posting_date',
    title: 'party',
    amount: 'total_amount',
    meta: ['entry_type', 'voucher_no', 'mode_of_payment'],
    chips: ['fromDate', 'toDate', 'entryType', 'search'],
  };

  usePagination = true;

  fromDate?: string;
  toDate?: string;
  entryType?: string = 'All';
  search?: string;

  async setDefaultFilters() {
    if (!this.toDate) {
      const { fromDate, toDate } = await this.getDefaultFilters();
      this.toDate = toDate as string;
      this.fromDate = fromDate as string;
    }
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
        fieldtype: 'Select',
        label: t`Type`,
        fieldname: 'entryType',
        options: [
          { label: t`All`, value: 'All' },
          { label: t`Sale`, value: 'Sale' },
          { label: t`Sale Return`, value: 'Sale Return' },
          { label: t`Purchase`, value: 'Purchase' },
          { label: t`Purchase Return`, value: 'Purchase Return' },
          { label: t`Payment In`, value: 'Payment In' },
          { label: t`Payment Out`, value: 'Payment Out' },
          { label: t`Transfer`, value: 'Transfer' },
          { label: t`Journal`, value: 'Journal' },
        ],
      },
      {
        fieldtype: 'Data',
        label: t`Search`,
        placeholder: t`Reference or party...`,
        fieldname: 'search',
      },
    ] as Field[];
  }

  getActions(): Action[] {
    return getCommonExportActions(this);
  }
}
