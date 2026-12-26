import { t } from 'fyo';
import { Action } from 'fyo/model/types';
import { handleErrorWithDialog } from 'src/errorHandling';
import { downloadFile } from 'src/utils/browser';
import { showToast } from 'src/utils/interactive';
import { call } from 'src/web/api';
import { Report } from './Report';
import { canExportReport, toServerFilters } from './serverReport';
import { ExportExtension } from './types';

const EXPORT_REPORT = 'frappe_books.reports.export.export_report';

export default function getCommonExportActions(report: Report): Action[] {
  return getExportActions(report, exportReport);
}

/** CSV and JSON export actions, shown only when the user can export the report; the server checks it again. */
export function getExportActions<T extends Report>(
  report: T,
  exporter: (extension: ExportExtension, report: T) => Promise<void>
): Action[] {
  if (!canExportReport(report.serverReportName)) {
    return [];
  }

  const exportExtension = ['csv', 'xlsx', 'json'] as ExportExtension[];
  return exportExtension.map((ext) => ({
    group: t`Export`,
    label: ext.toUpperCase(),
    type: 'primary',
    action: async () => {
      await exporter(ext, report);
    },
  }));
}

/** Saves the file the server makes of the report's rows for its filters. */
export async function exportReport(
  extension: ExportExtension,
  report: Report
) {
  try {
    const data = await getServerExport(extension, report);
    if (extension === 'xlsx') {
      const binary = atob(data);
      const bytes = new Uint8Array(binary.length);
      for (let i = 0; i < binary.length; i += 1) {
        bytes[i] = binary.charCodeAt(i);
      }
      const blob = new Blob([bytes], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${report.reportName}.xlsx`;
      link.click();
      URL.revokeObjectURL(url);
      showToast({ message: t`Export successful`, type: 'success' });
      return;
    }
    saveExportData(data, `${report.reportName}.${extension}`);
  } catch (error) {
    await handleErrorWithDialog(error, undefined, true);
  }
}

/** The server's CSV or JSON file of the report's rows for its filters, if the user may export it. */
export async function getServerExport(
  extension: ExportExtension,
  report: Report
): Promise<string> {
  return await call<string>(EXPORT_REPORT, {
    report_name: report.serverReportName,
    filters: toServerFilters(report.filterMap),
    file_format: extension,
    title: report.reportName,
  });
}

export function saveExportData(
  data: string,
  fileName: string,
  message?: string
) {
  downloadFile(data, fileName, 'text/plain;charset=utf-8');
  message ??= t`Export successful`;
  showToast({ message, type: 'success' });
}
