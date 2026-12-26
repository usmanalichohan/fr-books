import { ArApAging } from './Aging/ArApAging';
import { BalanceSheet } from './BalanceSheet/BalanceSheet';
import { CashFlow } from './CashFlow/CashFlow';
import { Daybook } from './Daybook/Daybook';
import { GeneralLedger } from './GeneralLedger/GeneralLedger';
import { GSTR1 } from './GoodsAndServiceTax/GSTR1';
import { GSTR2 } from './GoodsAndServiceTax/GSTR2';
import { GrossProfitByItem } from './GrossProfit/GrossProfit';
import { PosShifts } from './PosShifts/PosShifts';
import { PosSummary } from './PosSummary/PosSummary';
import { ProfitAndLoss } from './ProfitAndLoss/ProfitAndLoss';
import { TrialBalance } from './TrialBalance/TrialBalance';
import { StockBalance } from './inventory/StockBalance';
import { StockLedger } from './inventory/StockLedger';

export const reports = {
  GeneralLedger,
  ProfitAndLoss,
  BalanceSheet,
  CashFlow,
  TrialBalance,
  ArApAging,
  Daybook,
  PosSummary,
  PosShifts,
  GrossProfitByItem,
  GSTR1,
  GSTR2,
  StockLedger,
  StockBalance,
} as const;

export type ReportClass = (typeof reports)[keyof typeof reports];
export type ReportName = keyof typeof reports;

/** The reports Books shows, by route name. */
export function getReports(): Partial<Record<ReportName, ReportClass>> {
  return reports;
}
