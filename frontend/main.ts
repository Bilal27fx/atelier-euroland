import type { Issuer, WorkshopSnapshot } from "../shared/workshop.ts"
import { change, countryName, date, escape, label, quantity, webUrl } from "./format.ts"
import { renderInvestment } from "./investment.ts"
import { connectTable, issuerLink, metric } from "./view.ts"

const content = document.querySelector<HTMLElement>("#content")!
const asOf = document.querySelector("#as-of")!
let snapshot: WorkshopSnapshot | undefined

document.querySelector(".skip")?.addEventListener("click", (event) => {
  event.preventDefault()
  content.focus()
})

const fold = (text: string) => text.normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase("fr")

function renderResearch(data: WorkshopSnapshot) {
  const sectors = [...new Set(data.issuers.flatMap((issuer) => issuer.sector ?? []))].sort()
  const countries = [...new Set(data.issuers.flatMap((issuer) => issuer.country ?? []))]
    .sort((a, b) => countryName(a).localeCompare(countryName(b), "fr"))
  content.innerHTML = `
    <div class="heading"><div><h1 id="universe-title">Recherche</h1><p>${data.issuers.length} émetteurs · Financial Modeling Prep</p></div></div>
    <section aria-labelledby="universe-title">
      <div class="filters">
        <label>Émetteur<input id="search" type="search" placeholder="Nom, ticker ou ISIN" autocomplete="off"></label>
        <label>Secteur<select id="sector"><option value="">Tous les secteurs</option>${sectors.map((sector) => `<option value="${escape(sector)}">${escape(sector)}</option>`).join("")}</select></label>
        <label>Pays<select id="country"><option value="">Tous les pays</option>${countries.map((country) => `<option value="${escape(country)}">${escape(countryName(country))}</option>`).join("")}</select></label>
      </div>
      <div class="table-scroll" tabindex="0" role="region" aria-label="Émetteurs de l’univers de recherche">
        <table><thead><tr><th scope="col">Émetteur</th><th scope="col">Secteur</th><th class="number" scope="col">Cours</th><th class="number" scope="col">Perf. 1 an</th><th class="number" scope="col">Écart MSCI EMU</th><th class="number" scope="col">Poids MSCI EMU</th></tr></thead><tbody></tbody></table>
      </div>
      <div class="pagination"></div>
    </section>`
  const search = content.querySelector<HTMLInputElement>("#search")!
  const sectorFilter = content.querySelector<HTMLSelectElement>("#sector")!
  const countryFilter = content.querySelector<HTMLSelectElement>("#country")!
  const update = connectTable(content, () => {
    const query = fold(search.value.trim())
    return data.issuers.filter((issuer) =>
      (!sectorFilter.value || issuer.sector === sectorFilter.value)
      && (!countryFilter.value || issuer.country === countryFilter.value)
      && fold(`${issuer.name} ${issuer.id} ${issuer.isin ?? ""}`).includes(query))
  }, (issuer) => `
    <tr><th scope="row">${issuerLink(issuer.id, issuer.name)}<small class="ticker">${escape(issuer.id)}</small></th>
    <td>${label(issuer.sector)}</td><td class="number">${quantity(issuer.close, issuer.currency ?? "")}</td>
    <td class="number">${change(issuer.return1y)}</td><td class="number">${change(issuer.vsBenchmark, "pts")}</td>
    <td class="number">${quantity(issuer.benchmarkWeight, "%")}</td></tr>`, 6)
  search.addEventListener("input", update)
  sectorFilter.addEventListener("change", update)
  countryFilter.addEventListener("change", update)
}

function renderIssuer(issuer: Issuer) {
  const { news } = issuer
  const url = webUrl(news?.url ?? null)
  const metadata = [issuer.id, issuer.isin, issuer.sector, issuer.country && countryName(issuer.country)].filter(Boolean).join(" · ")
  const newsStory = news ? `
    <p class="news-title">${url ? `<a href="${url}" target="_blank" rel="noopener noreferrer">${escape(news.title)} <span aria-hidden="true">↗</span></a>` : escape(news.title)}</p>
    <p class="muted">${[news.publisher, news.date && date(news.date)].filter(Boolean).map((text) => escape(text!)).join(" · ")}</p>`
    : '<p class="muted">Aucune actualité dans l’export.</p>'
  content.innerHTML = `
    <a class="back" href="#research">← Univers de recherche</a>
    <div class="heading"><div><h1>${escape(issuer.name)}</h1><p>${escape(metadata)}</p></div></div>
    <dl class="metrics">
      ${metric("Dernier cours", quantity(issuer.close, issuer.currency ?? ""), date(issuer.closeDate))}
      ${metric("Performance 1 mois", change(issuer.return1m))}
      ${metric("Performance 1 an", change(issuer.return1y))}
      ${metric("Écart MSCI EMU", change(issuer.vsBenchmark, "pts"), issuer.vsBenchmarkSince ? `Depuis le ${date(issuer.vsBenchmarkSince)}` : "")}
    </dl>
    <div class="issuer-grid">
      <section class="panel" aria-labelledby="fundamentals-title">
        <header class="panel-header"><h2 id="fundamentals-title">Fondamentaux</h2></header>
        <dl class="facts">
          ${metric("Capitalisation", quantity(issuer.marketCap, issuer.currency ?? "", false, true))}
          ${metric("VE / EBITDA", quantity(issuer.evToEbitda, "×"))}
          ${metric("Dette nette / EBITDA", quantity(issuer.netDebtToEbitda, "×"))}
          ${metric("Croissance du chiffre d’affaires", change(issuer.revenueGrowth))}
          ${metric("Marge opérationnelle", quantity(issuer.operatingMargin, "%"))}
          ${metric("Poids dans le MSCI EMU", quantity(issuer.benchmarkWeight, "%"))}
          ${metric("Poids Euroland simulé", quantity(issuer.fundWeight ?? "0", "%"))}
        </dl>
      </section>
      <section class="panel news"><h2>Dernière actualité</h2>${newsStory}</section>
    </div>`
}

function renderRoute() {
  if (!snapshot) return
  const route = location.hash.slice(1)
  const research = route === "research" || route.startsWith("research/")
  const view = research ? "research" : "investment"
  const issuer = research && snapshot.issuers.find((item) => route === `research/${encodeURIComponent(item.id)}`)
  const title = research ? "Recherche" : "Investment"
  document.title = `Euroland · ${issuer ? issuer.name : title}`
  document.querySelectorAll<HTMLElement>("nav [data-view]").forEach((item) => {
    if (item.dataset.view === view) item.setAttribute("aria-current", "page")
    else item.removeAttribute("aria-current")
  })

  if (issuer) renderIssuer(issuer)
  else if (route.startsWith("research/")) {
    content.innerHTML = '<div class="heading"><h1>Émetteur introuvable</h1></div><a class="button" href="#research">Revenir à la recherche</a>'
  } else if (research) renderResearch(snapshot)
  else renderInvestment(content, snapshot)
}

async function load() {
  content.setAttribute("aria-busy", "true")
  content.innerHTML = '<p role="status">Chargement des données…</p>'
  try {
    const response = await fetch(new URL("api/workshop.json", document.baseURI))
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    snapshot = await response.json() as WorkshopSnapshot
    asOf.textContent = `Marché · ${date(snapshot.marketAsOf)}`
    renderRoute()
  } catch {
    snapshot = undefined
    content.innerHTML = '<h1>Données indisponibles</h1><p role="alert">Le tableau de bord n’a pas pu charger les données.</p><button id="retry" type="button">Réessayer</button>'
    content.querySelector("#retry")?.addEventListener("click", () => void load())
  } finally {
    content.setAttribute("aria-busy", "false")
  }
}

addEventListener("hashchange", () => {
  renderRoute()
  content.focus({ preventScroll: true })
  scrollTo(0, 0)
})
void load()
