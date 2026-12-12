import { parse } from "csv-parse/browser/esm/sync"

const files = {
  fund: ["as_of", "fund_id", "issuer_id", "weight_pct"],
  benchmark: ["as_of", "benchmark_id", "issuer_id", "weight_pct"],
  universe: [
    "as_of", "issuer_id", "name", "sector", "country", "credit_spread_bps",
    "spread_change_1m_bps", "net_debt_to_ebitda", "event_date", "latest_event",
  ],
} as const

type Dataset = keyof typeof files
type CsvRecord = Record<string, string>

function parseTable(name: Dataset, input: string): CsvRecord[] {
  const rows = parse<CsvRecord>(input, {
    bom: true,
    skip_empty_lines: true,
    columns(headers) {
      const expected = files[name]
      if (headers.length !== expected.length || expected.some((column) => !headers.includes(column))) {
        throw new Error(`${name}.csv ne contient pas les colonnes attendues.`)
      }
      return headers
    },
  })
  if (!rows.length) throw new Error(`${name}.csv est vide.`)

  const keys = new Set<string>()
  for (const { issuer_id: id } of rows) {
    if (!id || keys.has(id)) throw new Error(`Identifiant manquant ou en double dans ${name}.csv (${id}).`)
    keys.add(id)
  }
  return rows
}

export function parseSnapshot(inputs: Record<Dataset, string>) {
  const fund = parseTable("fund", inputs.fund)
  const benchmark = parseTable("benchmark", inputs.benchmark)
  const universe = parseTable("universe", inputs.universe)
  const asOf = fund[0].as_of

  if (!/^\d{4}-\d{2}-\d{2}$/.test(asOf) || [...fund, ...benchmark, ...universe].some((row) => row.as_of !== asOf)) {
    throw new Error("Les trois fichiers doivent partager une date d’observation.")
  }

  const universeIds = new Set(universe.map((row) => row.issuer_id))
  for (const { issuer_id: id, weight_pct: weight } of [...fund, ...benchmark]) {
    if (!universeIds.has(id)) throw new Error(`Émetteur absent de l’univers (${id}).`)
    if (weight.trim() === "" || !Number.isFinite(Number(weight)) || Number(weight) < 0 || Number(weight) > 100) {
      throw new Error(`Poids invalide pour l’émetteur ${id}.`)
    }
  }
  return { asOf, fund, benchmark, universe }
}
