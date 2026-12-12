import { parse } from "csv-parse/sync"

type CsvRecord = Record<string, string>

function parseTable(name: string, input: string, requiredColumns: readonly string[]) {
  const rows = parse<CsvRecord>(input, {
    bom: true,
    skip_empty_lines: true,
    columns(headers) {
      if (requiredColumns.some((column) => !headers.includes(column))) {
        throw new Error(`${name}.csv ne contient pas les colonnes attendues.`)
      }
      return headers
    },
  })
  if (!rows.length) throw new Error(`${name}.csv est vide.`)
  return rows
}

export function parseSnapshot(inputs: { benchmark: string; universe: string }) {
  const benchmark = parseTable("benchmark", inputs.benchmark, [
    "issuer_id", "reference_key", "weight_pct", "match_status",
  ])
  const universe = parseTable("universe", inputs.universe, ["issuer_id", "name"])
  const universeIds = new Set<string>()
  for (const { issuer_id: id } of universe) {
    if (!id || universeIds.has(id)) throw new Error(`Identifiant manquant ou en double dans universe.csv (${id}).`)
    universeIds.add(id)
  }

  const references = new Set<string>()
  for (const { issuer_id: id, reference_key: key, weight_pct: weight, match_status: status } of benchmark) {
    if (!key || references.has(key)) throw new Error(`Référence manquante ou en double dans benchmark.csv (${key}).`)
    references.add(key)
    if (status === "resolved" ? !universeIds.has(id) : status !== "unresolved" || id !== "") {
      throw new Error(`Rapprochement invalide dans benchmark.csv (${id || key}).`)
    }
    const percent = Number(weight)
    if (!weight.trim() || !Number.isFinite(percent) || percent < 0 || percent > 100) {
      throw new Error(`Poids invalide dans benchmark.csv (${id || key}).`)
    }
  }
  return { benchmark, universe }
}
