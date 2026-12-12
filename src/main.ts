import "./style.css"
import { parseSnapshot } from "./snapshot.ts"

const names = ["fund", "benchmark", "universe"] as const

async function loadFiles() {
  const [fund, benchmark, universe] = await Promise.all(names.map(async (name) => {
    const link = document.querySelector<HTMLAnchorElement>(`[data-file="${name}"]`)!
    const response = await fetch(link.href)
    if (!response.ok) throw new Error(`Impossible de lire ${name}.csv.`)
    return response.text()
  }))
  return parseSnapshot({ fund, benchmark, universe })
}

const status = document.querySelector("#status")!
try {
  const snapshot = await loadFiles()
  const date = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeZone: "UTC" })
    .format(new Date(snapshot.asOf))
  status.textContent = `Données synthétiques · photographie du ${date}`
  for (const name of names) {
    const count = snapshot[name].length
    document.querySelector(`#${name}-count`)!.textContent = `${count} émetteurs`
  }
} catch (error) {
  status.textContent = error instanceof Error ? error.message : "Lecture des données impossible."
}
