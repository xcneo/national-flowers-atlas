const NATIVITY = {
  endemic: ["Endemic", "#17452f"],
  native: ["Native", "#4f8a55"],
  mixed: ["Mixed", "#d9a441"],
  not_native: ["Not native", "#b5432f"],
  introduced: ["Introduced", "#b5432f"],
  cultivated: ["Cultivated", "#8a5a9e"],
  unresolved: ["Unresolved", "#8d8678"],
  not_applicable: ["No counted emblem", "#d8d2c4"],
};
const STATUS = {
  designated: ["Designated", "#2f5d7c"],
  recognised: ["Recognised, instrument not identified", "#5d7f96"],
  reported: ["Reported by Lim et al. only", "#7d93b5"],
  conflicting: ["Conflicting sources", "#c0642a"],
  public_vote: ["Public vote", "#9a5a8c"],
  widely_cited: ["Widely cited", "#a9c4a0"],
  none: ["No official emblem", "#cfc6b0"],
  unconfirmed: ["Unconfirmed", "#e9e4d8"],
};
const BASIS = {
  statutory: "Statutory",
  executive_instrument: "Executive instrument",
  administrative: "Administrative recognition",
  unspecified: "Reported by Lim et al. only",
  unofficial: "Unofficial",
};
const COUNTED = new Set(["designated", "recognised", "reported"]);
const countryStatus = (c) => c.official_status;
function statusCounts() {
  return atlas.summary.official_status;
}
const andList = (items) => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items[items.length - 1]}`);
const TYPE = { flower: "National flower", tree: "National tree", plant: "National plant", fruit: "National fruit", crop: "National crop" };
const EVIDENCE = {
  constitution: "Constitution",
  statute: "Statute",
  legislative_resolution: "Legislative resolution",
  executive_instrument: "Executive instrument",
  government_page: "Government page",
  parliamentary_record: "Parliamentary record",
  correspondence_compilation: "Correspondence compilation",
  scholarly_literature: "Scholarly literature",
  institutional_page: "Institutional page",
  news_media: "News media",
  encyclopedia: "Encyclopedia",
};
const EVIDENCE_ORDER = Object.keys(EVIDENCE);

const $ = (id) => document.getElementById(id);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const link = (url, text) => `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(text)}</a>`;
const pct = (n, total) => Math.round((100 * n) / total);

let atlas, byCountry = {}, recordsBy = {}, sources = {}, taxa = {};
let mode = "nativity", layer, dots, map, selected = null;
const WORLD = [[-56, -168], [80, 180]];

function restyle() {
  if (!layer) return;
  layer.setStyle(styleFor);
  dots.eachLayer((d) => d.setStyle(dotStyle(d.country)));
}
function dotStyle(c) {
  return { radius: 4, color: c.country_code === selected ? "#111" : "#555", weight: c.country_code === selected ? 2.5 : 0.8, fillColor: scale()[classOf(c)][1], fillOpacity: 1 };
}
function bind(l, c) {
  l.bindTooltip(() => `${esc(c.country)}: ${scale()[classOf(c)][0]}`, { sticky: true });
  l.on("click", () => select(c.country_code));
}
// Bounds of the largest polygon, so overseas islands and the antimeridian do not distort the view.
function mainBounds(f) {
  const size = (b) => (b.getNorth() - b.getSouth()) * (b.getEast() - b.getWest());
  return f.geometry.coordinates.map((p) => L.latLngBounds(p[0].map(([x, y]) => [y, x]))).reduce((a, b) => (size(b) > size(a) ? b : a));
}

function badge(value, scale) {
  const [label, color] = scale[value];
  return `<span class="badge"><i style="background:${color}"></i>${label}</span>`;
}

function bar(title, scale, keys, counts) {
  const total = keys.reduce((sum, k) => sum + counts[k], 0);
  const shown = keys.filter((k) => counts[k]);
  return `<figure class="bar"><figcaption>${title}</figcaption>
    <div class="track" role="img" aria-label="${shown.map((k) => `${scale[k][0]}: ${counts[k]}`).join(", ")}">
      ${shown.map((k) => `<span style="flex:${counts[k]};background:${scale[k][1]}" title="${scale[k][0]}: ${counts[k]}"></span>`).join("")}
    </div>
    <ul>${shown.map((k) => `<li><i style="background:${scale[k][1]}"></i>${scale[k][0]} <b>${counts[k]}</b> <small>${pct(counts[k], total)}%</small></li>`).join("")}</ul></figure>`;
}

function renderFindings() {
  const s = atlas.summary;
  const a = s.audit;
  const stats = [
    [s.countries, "countries and territories covered"],
    [a.designated_countries, "have a designated emblem"],
    [a.recognised_countries, "have government recognition, and no instrument identified"],
    [a.reported_countries, "rest only on Lim et al. (2013)"],
  ];
  $("stats").innerHTML = stats.map(([n, t]) => `<div class="stat"><b>${n}</b><span>${t}</span></div>`).join("");
  $("caveat").innerHTML = `<p><strong>${a.designated_countries} countries have a designated emblem.</strong> Of these, the instrument itself was read for ${a.designated_countries_instrument}. Guatemala and Taiwan rest on a government page describing an instrument. Those instruments were not opened. A government page that only names an emblem is recognition, not designation. A Lim et al. report is a lead. Added together, the three classes are countries with a designation, recognition or report. <a href="methodology.html#methodology/designation%20status">Designation status</a></p>`;
  $("caveat").hidden = false;
  $("bars").innerHTML =
    bar(`Status of ${s.countries} countries and territories`, STATUS, Object.keys(STATUS), statusCounts()) +
    bar("Nativity where an emblem is designated, recognised or reported", NATIVITY, ["endemic", "native", "mixed", "not_native", "cultivated", "unresolved"], s.country_nativity);
}

function sourceLink(id, url, locator) {
  const s = sources[id];
  return link(url || s.url, s.title) + (locator ? `, ${esc(locator)}` : "");
}

function chain(r) {
  const steps = [
    ["Source", esc(r.source_statement)],
    ["Taxonomic interpretation", esc(r.taxonomic_interpretation)],
    ["Biogeographical interpretation", esc(r.biogeographical_interpretation)],
    ["Atlas classification", esc(atlas.rule_labels[r.nativity_rule])],
  ];
  return steps.map(([h, t]) => `<li><b>${h}</b><span>${t}</span></li>`).join("");
}

function recordBlock(r) {
  const name = r.accepted_taxon || r.scientific_name;
  const t = taxa[r.wcvp_id];
  const kind = COUNTED.has(r.official_status) ? `${STATUS[r.official_status][0]} · ${TYPE[r.designation_type]}` : `${STATUS[r.official_status][0]} · ${r.designation_type}`;
  const date = r.adopted_date ? ` · ${esc(r.adopted_date.slice(0, 4))}` : "";
  const facts = [
    ["Declared as", `${esc(r.declared_name)} (${esc(r.declared_designation)})`],
    ["Basis", `${BASIS[r.designation_basis]}. ${esc(atlas.vocabularies.designation_basis[r.designation_basis])}`],
    r.adopted_date || r.adopted_note ? ["Adopted", [esc(r.adopted_date), esc(r.adopted_note)].filter(Boolean).join(". ")] : null,
    ["Source", sourceLink(r.source_id, r.source_url, r.source_locator)],
    r.identification_source_id && r.identification_source_id !== r.source_id ? ["Identification", sourceLink(r.identification_source_id)] : null,
    r.supporting_source_ids.length ? ["Also consulted", r.supporting_source_ids.map((id) => sourceLink(id)).join("; ")] : null,
    t ? ["Checklist", `${r.powo_url ? link(r.powo_url, name) : esc(name)} ${esc(r.taxonomic_authority)}, ${esc(r.family)}`] : null,
    t && t.synonym_count ? ["Synonyms", esc(t.synonyms.slice(0, 5).join("; ")) + (t.synonym_count > 5 ? ` and ${t.synonym_count - 5} more` : "")] : null,
    r.native_regions.length ? ["Native regions", esc(r.native_regions.slice(0, 12).join(", ")) + (r.native_regions.length > 12 ? ` and ${r.native_regions.length - 12} more` : "")] : null,
    r.alternative_taxon ? ["Alternative", `If read as <i>${esc(r.alternative_taxon)}</i>: ${NATIVITY[r.alternative_nativity][0].toLowerCase()}`] : null,
  ].filter(Boolean);
  return `<article class="record">
    <p class="meta">${kind}${date}</p>
    <h3>${esc(r.plant_name)}</h3>
    <p class="sci"><i>${esc(name)}</i> ${esc(r.taxonomic_authority)}</p>
    <div class="badges">${badge(r.official_status, STATUS)}${badge(r.nativity_status, NATIVITY)}</div>
    <p>${esc(r.biogeographical_interpretation)}</p>
    ${r.classification_notes ? `<p class="note">${esc(r.classification_notes)}</p>` : ""}
    <details><summary>Evidence and reasoning</summary>
      <ol class="chain compact">${chain(r)}</ol>
      <dl>${facts.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>
    </details>
  </article>`;
}

function renderPanel(c) {
  const all = recordsBy[c.country_code] || [];
  const counted = all.filter((r) => COUNTED.has(r.official_status));
  const other = all.filter((r) => !COUNTED.has(r.official_status));
  $("panel-body").innerHTML = `
    <h3 class="country">${esc(c.country)}</h3>
    <div class="badges">${badge(countryStatus(c), STATUS)}${counted.length ? badge(c.country_nativity, NATIVITY) : ""}</div>
    ${c.mixed_basis ? `<p class="muted">${esc(atlas.vocabularies.mixed_basis[c.mixed_basis])}</p>` : ""}
    ${counted.length ? `<p>${esc(c.status_explanation)}</p>` : `<p>${esc(c.status_explanation)}</p>
      <p class="meta">Source: ${sourceLink(c.source_id, c.source_url, c.source_locator)}${c.supporting_source_ids.map((id) => "; " + sourceLink(id)).join("")}</p>`}
    ${c.notes ? `<p class="note">${esc(c.notes)}</p>` : ""}
    ${counted.map(recordBlock).join("")}
    ${other.length ? `<h4>Other claims</h4>${other.map(recordBlock).join("")}` : ""}`;
  $("panel-body").scrollTop = 0;
}

function classOf(c) {
  return mode === "nativity" ? c.country_nativity : countryStatus(c);
}
function scale() {
  return mode === "nativity" ? NATIVITY : STATUS;
}
function styleFor(f) {
  const c = byCountry[f.properties.code];
  const on = c && c.country_code === selected;
  return { color: on ? "#111" : "#fbf8f0", weight: on ? 2.2 : 0.6, fillColor: c ? scale()[classOf(c)][1] : "#eeeae0", fillOpacity: 1 };
}

function renderLegend() {
  const s = atlas.summary;
  const counts = mode === "nativity" ? s.country_nativity : statusCounts();
  const vocab = mode === "nativity" ? atlas.vocabularies.country_nativity : atlas.vocabularies.official_status;
  const title = mode === "nativity" ? "Nativity of counted emblems" : "Designation status";
  const hint = mode === "nativity" ? "Is the plant native to the country?" : "Was a designating instrument read, a government page only, or only a Lim et al. report?";
  $("legend").innerHTML = `<p><b>${title}</b> <span class="muted">${hint}</span></p><ul>${Object.keys(counts).filter((k) => counts[k])
    .map((k) => `<li title="${esc(vocab[k])}"><i style="background:${scale()[k][1]}"></i>${scale()[k][0]} <small>${counts[k]}</small></li>`).join("")}</ul>`;
}

function select(code, { zoom = false } = {}) {
  const c = byCountry[code];
  if (!c) return;
  selected = code;
  $("country-select").value = code;
  renderPanel(c);
  history.replaceState(null, "", `#country=${code}`);
  if (!layer) return;
  restyle();
  layer.eachLayer((l) => {
    if (l.feature.properties.code !== code) return;
    l.bringToFront();
    if (zoom) map.fitBounds(mainBounds(l.feature), { maxZoom: 5, padding: [60, 60] });
  });
}

function renderMap(geo) {
  map = L.map("map", { minZoom: 0, maxZoom: 7, zoomSnap: 0.25, zoomDelta: 0.5, scrollWheelZoom: false });
  dots = L.layerGroup();
  map.attributionControl.setPrefix(false).addAttribution("Natural Earth");
  layer = L.geoJSON(geo, {
    filter: (f) => f.properties.code !== "ATA",
    style: styleFor,
    onEachFeature: (f, l) => {
      const c = byCountry[f.properties.code];
      if (!c) return;
      bind(l, c);
      const b = mainBounds(f);
      if (Math.max(b.getNorth() - b.getSouth(), b.getEast() - b.getWest()) < 1.2) {
        const d = L.circleMarker(b.getCenter(), dotStyle(c)).addTo(dots);
        d.country = c;
        bind(d, c);
      }
      l.on("add", () => l.getElement().setAttribute("data-iso", c.country_code));
    },
  }).addTo(map);
  dots.addTo(map);
  map.fitBounds(WORLD);
  const Reset = L.Control.extend({
    onAdd() {
      const box = L.DomUtil.create("div", "leaflet-bar");
      const btn = L.DomUtil.create("button", "reset-map", box);
      btn.type = "button";
      btn.textContent = "World view";
      L.DomEvent.disableClickPropagation(box);
      btn.addEventListener("click", () => map.fitBounds(WORLD));
      return box;
    },
  });
  new Reset({ position: "topright" }).addTo(map);
}

function renderCitation() {
  const r = atlas.release;
  $("citation").textContent = `${r.author} (${r.date.slice(0, 4)}). ${r.title} (version ${r.version}) [Data set].${r.doi ? ` https://doi.org/${r.doi}` : ""}`;
  $("copy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText($("citation").textContent);
      $("copy").textContent = "Copied";
    } catch {
      $("copy").textContent = "Select the text to copy it";
    }
  });
  if ($("ack-wcvp")) $("ack-wcvp").innerHTML = `Taxonomy and native ranges come from the ${link(r.wcvp.doi, "World Checklist of Vascular Plants")} (version ${esc(r.wcvp.version)}), edited by R. Govaerts and facilitated by the Royal Botanic Gardens, Kew, used under ${link(r.wcvp.licence_url, r.wcvp.licence)}.`;
}

function sourceMatches(source, query, kind) {
  if (kind && source.evidence_type !== kind) return false;
  if (!query) return true;
  return [source.source_id, source.title, source.publisher, source.year, source.url].join(" ").toLowerCase().includes(query);
}

function renderRegister() {
  const query = $("source-search").value.trim().toLowerCase();
  const kind = $("source-kind").value;
  const rows = atlas.sources.filter((s) => sourceMatches(s, query, kind));
  $("register-count").textContent = rows.length === atlas.sources.length
    ? `${rows.length} sources`
    : `${rows.length} of ${atlas.sources.length} sources`;
  if (!rows.length) {
    $("source-register").innerHTML = "<p>No source matches that search.</p>";
    return;
  }
  $("source-register").innerHTML = EVIDENCE_ORDER.map((type) => {
    const group = rows.filter((s) => s.evidence_type === type)
      .sort((a, b) => (a.publisher || "").localeCompare(b.publisher || "") || a.title.localeCompare(b.title));
    if (!group.length) return "";
    const items = group.map((s) => {
      const year = s.year ? ` (${esc(s.year)})` : "";
      return `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a>${year}. ${esc(s.publisher)}. <span class="muted">${esc(s.source_id)}</span></li>`;
    }).join("");
    return `<h3>${esc(EVIDENCE[type])}</h3><ol class="bib">${items}</ol>`;
  }).join("");
}

function renderReferences() {
  const kinds = $("source-kind");
  EVIDENCE_ORDER.forEach((type) => kinds.add(new Option(EVIDENCE[type], type)));
  $("source-search").addEventListener("input", renderRegister);
  kinds.addEventListener("change", renderRegister);
  renderRegister();
  const mark = () => {
    const hash = location.hash || "#cite";
    document.querySelectorAll(".doc-nav a").forEach((a) => {
      if (a.hash === hash) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
  };
  window.addEventListener("hashchange", mark);
  mark();
  const target = location.hash && document.getElementById(location.hash.slice(1));
  if (target) target.scrollIntoView({ behavior: "instant", block: "start" });
}

async function getJSON(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  return res.json();
}

async function main() {
  if (!$("stats") && !$("map") && !$("citation") && !$("source-register")) return;
  atlas = await getJSON("data/processed/atlas.json");
  for (const c of atlas.countries) byCountry[c.country_code] = c;
  for (const r of atlas.designations) (recordsBy[r.country_code] ||= []).push(r);
  for (const s of atlas.sources) sources[s.source_id] = s;
  for (const t of atlas.taxa) taxa[t.wcvp_id] = t;

  if ($("stats")) renderFindings();
  if ($("citation")) renderCitation();
  if ($("source-register")) renderReferences();
  if (!$("map")) return;

  renderLegend();
  const picker = $("country-select");
  [...atlas.countries].sort((a, b) => a.country.localeCompare(b.country))
    .forEach((c) => picker.add(new Option(c.country, c.country_code)));
  picker.addEventListener("change", () => select(picker.value, { zoom: true }));

  document.querySelectorAll("[data-mode]").forEach((btn) => btn.addEventListener("click", () => {
    mode = btn.dataset.mode;
    document.querySelectorAll("[data-mode]").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
    renderLegend();
    restyle();
  }));

  const fromHash = () => {
    const m = location.hash.match(/^#country=([A-Z]{3})$/);
    if (m && byCountry[m[1]]) select(m[1], { zoom: true });
  };
  window.addEventListener("hashchange", fromHash);
  try {
    renderMap(await getJSON("data/processed/countries.geojson"));
  } catch (err) {
    $("map").textContent = "The map could not be loaded. Use the country list instead.";
    console.error(err);
  }
  fromHash();
}

main().catch((err) => {
  const target = $("panel-body") || $("stats") || $("citation");
  if (target) target.textContent = "The atlas data could not be loaded. Open this page through a web server.";
  console.error(err);
});
