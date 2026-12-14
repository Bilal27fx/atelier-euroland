export type Issuer = {
  id: string
  name: string
  isin: string | null
  sector: string | null
  country: string | null
  currency: string | null
  close: string | null
  closeDate: string | null
  return1m: string | null
  return1y: string | null
  vsBenchmark: string | null
  vsBenchmarkSince: string | null
  marketCap: string | null
  evToEbitda: string | null
  netDebtToEbitda: string | null
  revenueGrowth: string | null
  operatingMargin: string | null
  benchmarkWeight: string | null
  fundWeight: string | null
  news: { title: string; date: string | null; publisher: string | null; url: string | null } | null
}

export type Constituent = {
  issuerId: string | null
  name: string
  weight: string
  currency: string | null
  sector: string | null
  country: string | null
  reason: string | null
}

export type Position = {
  issuerId: string
  name: string
  sector: string | null
  country: string | null
  weight: string
  benchmarkWeight: string
  activeWeight: number
}

export type Exposure = {
  key: string | null
  fundWeight: number
  benchmarkWeight: number
  activeWeight: number
}

export type WorkshopSnapshot = {
  fund: { name: string }
  portfolio: {
    simulated: boolean
    totalWeight: number
    positions: Position[]
    exposures: { sectors: Exposure[]; countries: Exposure[] }
  }
  marketAsOf: string | null
  benchmark: {
    name: string
    asOf: string
    totalWeight: number
    matched: number
    constituents: Constituent[]
  }
  issuers: Issuer[]
}

// ---------------------------------------------------------------------------
// API du moteur de stratégie (onglet Stratégies). Contrat de la tâche, à aligner sur
// backend/README.md de la branche agent-backend/moteur-api. Champs en camelCase.
// Unités : rendements mensuels en décimal ; frais en % du capital par an ; montants en EUR.

export type StrategyId = "A" | "B"

export type ApiSource = { provider: string; extractedOn: string; engine: string }

/** Champs communs à toutes les réponses. */
export type ApiEnvelope = {
  source: ApiSource
  units: Record<string, string>
  limits: string[]
  /** Vrai pour les JSON statiques écrits au build (démo GitHub Pages). */
  prerecorded?: boolean
}

export type StrategyParams = {
  /** Poids des piliers faible risque / rendement du dividende / momentum, en %. */
  pillarWeights: { lowRisk: number; dividendYield: number; momentum: number }
  longCount: number
  shortCount: number
  weighting: string
  maxWeightPct: number
  rebalancing: string
  hedge: string
  /** Cible de volatilité annuelle en % (B seulement), null sinon. */
  volTargetPct: number | null
}

export type StrategyStats = {
  sharpe: number
  /** Décimaux annuels. */
  annualReturn: number
  volatility: number
  maxDrawdown: number
  beta: number
  /** Multiple du capital par an. */
  turnover: number
  /** % du capital par an. */
  totalCostPct: number
  walkForwardSharpe?: number
}

export type StrategySummary = { id: StrategyId; name: string; params: StrategyParams; stats: StrategyStats }

export type StrategiesResponse = ApiEnvelope & { strategies: StrategySummary[] }

export type SeriesResponse = ApiEnvelope & {
  strategy: StrategyId
  /** AAAA-MM. */
  months: string[]
  /** Rendements mensuels nets de frais, en décimal. */
  returns: number[]
  value?: number[]
  drawdown?: number[]
  rollingBeta36m?: (number | null)[]
  calendarYears?: { year: number; strategy: number; stoxx600: number }[]
  /** STOXX 600 indice de prix, rendements mensuels en décimal. */
  stoxx600: number[]
  /** Taux sans risque (ESTER), rendement mensuel en décimal. */
  riskFree: number[]
}

export type CostLine = { pctPerYear: number; eurPerYear: number }

export type CostsResponse = ApiEnvelope & {
  strategy: StrategyId
  params: { spreadBps: number; repoBps: number; indexDivPct: number; capitalEur: number }
  costs: { spread: CostLine; repoMargin: CostLine; repoEster: CostLine; hedge: CostLine; total: CostLine }
  /** Turnover des jambes, multiple du capital par an (achats + ventes). */
  turnover: number
  sharpe: number
  annualReturn: number
  /** Série nette recalculée, rendements mensuels en décimal. */
  months?: string[]
  netReturns?: number[]
}

export type UniverseResponse = ApiEnvelope & (
  | { available: false }
  | { available: true; months: string[]; returns: number[] }
)
