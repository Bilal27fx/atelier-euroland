// Lecture de long_short_stoxx600/resultats/rets_v3.csv (date, A, B, STOXX600, RF, B_f).
// Unités : rendements mensuels en décimal ; B_f = facteur d’exposition de B.

export type ReturnsTable = {
  months: string[]
  A: number[]
  B: number[]
  STOXX600: number[]
  RF: number[]
}

export function parseReturnsCsv(text: string): ReturnsTable {
  const [header, ...lines] = text.trim().split(/\r?\n/)
  const columns = header!.split(",")
  const index = (name: string) => {
    const i = columns.indexOf(name)
    if (i < 0) throw new Error(`Colonne ${name} absente de rets_v3.csv`)
    return i
  }
  const [date, a, b, stoxx, rf] = ["date", "A", "B", "STOXX600", "RF"].map(index) as [number, number, number, number, number]
  const table: ReturnsTable = { months: [], A: [], B: [], STOXX600: [], RF: [] }
  for (const line of lines) {
    const cells = line.split(",")
    table.months.push(cells[date]!)
    table.A.push(Number(cells[a]))
    table.B.push(Number(cells[b]))
    table.STOXX600.push(Number(cells[stoxx]))
    table.RF.push(Number(cells[rf]))
  }
  return table
}
