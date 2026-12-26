import { t } from 'fyo';
import { Action } from 'fyo/model/types';
import getCommonExportActions from 'reports/commonExporter';
import { Report } from 'reports/Report';
import { PhoneLayout } from 'reports/types';
import { Field } from 'schemas/types';

export class ArApAging extends Report {
  static title = t`AR/AP Aging`;
  static reportName = 'ar-ap-aging';
  static serverReportName = 'Books AR/AP Aging';
  static phoneLayout: PhoneLayout = {
    type: 'entries',
    date: 'party',
    title: 'party',
    amount: 'total_outstanding',
    meta: ['current', 'bucket_1_30', 'bucket_31_60', 'bucket_61_90', 'bucket_90_plus'],
    chips: ['partyType', 'asOnDate', 'party'],
  };

  usePagination = true;

  partyType?: string = 'Customer';
  asOnDate?: string;
  party?: string;

  async setDefaultFilters() {
    if (!this.asOnDate) {
      const defaults = await this.getDefaultFilters();
      this.asOnDate = defaults.asOnDate as string;
      this.partyType = (defaults.partyType as string) || 'Customer';
    }
  }

  getFilters(): Field[] {
    return [
      {
        fieldtype: 'Select',
        label: t`Party Type`,
        fieldname: 'partyType',
        options: [
          { label: t`Customer`, value: 'Customer' },
          { label: t`Supplier`, value: 'Supplier' },
        ],
      },
      {
        fieldtype: 'Date',
        label: t`As On Date`,
        placeholder: t`As On Date`,
        fieldname: 'asOnDate',
      },
      {
        fieldtype: 'Data',
        label: t`Party`,
        placeholder: t`Party`,
        fieldname: 'party',
      },
    ] as Field[];
  }

  getActions(): Action[] {
    return getCommonExportActions(this);
  }
}
