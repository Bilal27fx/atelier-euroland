import type { Exposure, WorkshopSnapshot } from "../shared/workshop.ts"
import { countryName, date, escape, quantity } from "./format.ts"
import { connectTable, issuerLink, metric } from "./view.ts"

const sectorNames = new Map([
  ["Basic Materials", "Matériaux de base"],
  ["Communication Services", "Communication"],
  ["Consumer Cyclical", "Consommation cyclique"],
  ["Consumer Defensive", "Consommation défensive"],
  ["Energy", "Énergie"],
  ["Financial Services", "Services financiers"],
  ["Healthcare", "Santé"],
  ["Industrials", "Industrie"],
  ["Real Estate", "Immobilier"],
  ["Technology", "Technologie"],
  ["Utilities", "Services aux collectivités"],
])

const sectorName = (key: string | null) => key ? sectorNames.get(key) ?? key : "Non renseigné"
const delta = (value: number) => quantity(value, "pt", true).replace("-", "−")

function sectorPanel(rows: Exposure[]) {
  const scale = Math.max(1, ...rows.map((row) => Math.ceil(Math.abs(row.activeWeight))))
  return `
    <section class="panel" aria-labelledby="sector-title">
      <header class="panel-header panel-heading"><h2 id="sector-title">Secteurs vs benchmark</h2><span class="unit">points</span></header>
      <ul class="exposure-list sectors">${rows.map((row) => {
        const name = escape(sectorName(row.key))
        const size = Math.abs(row.activeWeight) / scale * 50
        const tip = `Euroland ${quantity(row.fundWeight, "%")} · MSCI EMU ${quantity(row.benchmarkWeight, "%")}`
        return `<li title="${tip}">
          <span>${name}<span class="visually-hidden"> · ${tip}</span></span>
          <span class="diverging-track" aria-hidden="true"><i style="left:${row.activeWeight < 0 ? 50 - size : 50}%;width:${size}%"></i></span>
          <span class="number ${row.activeWeight === 0 ? "muted" : ""}">${delta(row.activeWeight)}</span>
        </li>`
      }).join("")}</ul>
      <div class="exposure-axis" aria-hidden="true"><span><b>−${scale}</b><b>0</b><b>+${scale}</b></span></div>
    </section>`
}

function countryPanel(rows: Exposure[]) {
  const scale = Math.max(1, ...rows.map((row) => Math.max(row.fundWeight, row.benchmarkWeight)))
  return `
    <section class="panel" aria-labelledby="country-title">
      <header class="panel-header panel-heading"><h2 id="country-title">Exposition par pays</h2><span class="unit">%</span></header>
      <div class="country-exposures">
        <table class="country-table">
          <thead><tr><th scope="col">Pays</th><th aria-hidden="true"></th><th scope="col" class="number"><i aria-hidden="true" class="fund-mark"></i>Euroland</th><th scope="col" class="number"><i aria-hidden="true" class="benchmark-mark"></i>MSCI EMU</th></tr></thead>
          <tbody>${rows.map((row) => `<tr>
            <th scope="row">${escape(countryName(row.key))}</th>
            <td aria-hidden="true"><span class="country-bars"><i class="fund-mark" style="width:${row.fundWeight / scale * 100}%"></i>
            <i class="benchmark-mark" style="width:${row.benchmarkWeight / scale * 100}%"></i></span></td>
            <td class="number ${row.fundWeight === 0 ? "muted" : ""}">${quantity(row.fundWeight, "%")}</td>
            <td class="number">${quantity(row.benchmarkWeight, "%")}</td>
          </tr>`).join("")}</tbody>
        </table>
      </div>
    </section>`
}

export function renderInvestment(content: HTMLElement, data: WorkshopSnapshot) {
  const { benchmark, portfolio } = data
  content.innerHTML = `
    <div class="heading investment-heading">
      <div><h1>${escape(data.fund.name)}</h1>${portfolio.simulated ? '<p>Portefeuille simulé</p>' : ""}</div>
      <dl class="reference"><div><dt>Benchmark</dt><dd>${escape(benchmark.name)} <span>· iShares CSEMU</span></dd></div>
        <div><dt>Date de référence</dt><dd>${date(benchmark.asOf)}</dd></div></dl>
    </div>
    <dl class="metrics" aria-label="Chiffres Investment">
      ${metric("Positions", quantity(portfolio.positions.length))}
      ${metric("Poids des positions", quantity(portfolio.totalWeight, "%"))}
      ${metric("Constituants MSCI EMU", quantity(benchmark.constituents.length))}
      ${metric("Fiches FMP rapprochées", quantity(benchmark.matched))}
    </dl>
    <div class="book-grid">
      <section class="panel book-panel" aria-labelledby="holdings-title">
        <header class="panel-header panel-heading">
          <h2 id="holdings-title">Positions Euroland</h2>
          <div class="segments" role="group" aria-label="Composition affichée">
            <button type="button" aria-pressed="true" data-book="fund">Portefeuille</button>
            <button type="button" aria-pressed="false" data-book="benchmark">MSCI EMU</button>
          </div>
        </header>
        <div id="book-table"></div>
      </section>
      <div class="exposure-grid">
        ${sectorPanel(portfolio.exposures.sectors)}
        ${countryPanel(portfolio.exposures.countries)}
      </div>
    </div>`

  const composition = content.querySelector<HTMLElement>("#book-table")!
  const title = content.querySelector<HTMLElement>("#holdings-title")!
  const buttons = content.querySelectorAll<HTMLButtonElement>("[data-book]")

  function drawTable(showBenchmark: boolean) {
    title.textContent = showBenchmark ? "Composition du benchmark" : "Positions Euroland"
    buttons.forEach((button) => {
      button.setAttribute("aria-pressed", String((button.dataset.book === "benchmark") === showBenchmark))
    })
    const extraColumns = showBenchmark ? ""
      : '<th scope="col" class="number">MSCI EMU</th><th scope="col" class="number">Écart</th>'
    composition.innerHTML = `
      <div class="table-scroll" tabindex="0" role="region" aria-label="${title.textContent}">
        <table class="book-table"><thead><tr><th scope="col">Émetteur</th><th scope="col" class="book-classification">Secteur</th>
        <th scope="col" class="number">Poids</th>${extraColumns}</tr></thead><tbody></tbody></table>
      </div>
      <div class="pagination"></div>`
    if (showBenchmark) {
      connectTable(composition, () => benchmark.constituents, (row) => `
        <tr><th scope="row">${row.issuerId ? issuerLink(row.issuerId, row.name) : escape(row.name)}
          <small class="ticker">${row.issuerId ? escape(countryName(row.country)) : "Fiche FMP indisponible"}</small></th>
          <td class="book-classification">${escape(sectorName(row.sector))}</td>
          <td class="number">${quantity(row.weight, "%")}</td></tr>`, 3)
    } else {
      connectTable(composition, () => portfolio.positions, (row) => `
        <tr><th scope="row">${issuerLink(row.issuerId, row.name)}<small class="ticker">${escape(row.issuerId)} · ${escape(countryName(row.country))}</small></th>
          <td class="book-classification">${escape(sectorName(row.sector))}</td><td class="number">${quantity(row.weight, "%")}</td>
          <td class="number">${quantity(row.benchmarkWeight, "%")}</td><td class="number">${delta(row.activeWeight)}</td></tr>`, 5)
    }
  }

  buttons.forEach((button) => button.addEventListener("click", () => drawTable(button.dataset.book === "benchmark")))
  drawTable(false)
}
