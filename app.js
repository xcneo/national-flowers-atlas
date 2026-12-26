const COLORS = {
  native: "#2f6b45",
  endemic: "#1d4a30",
  not_native: "#a33b32",
  cultivated: "#a33b32",
  mixed: "#b8862e",
  unresolved: "#8d8678",
  none: "#d5cfc2",
  unconfirmed: "#b7b1a4",
  vote: "#3d5f8a",
  conflict: "#8a5a2b",
  plant: "#4f7d62",
};

const LABELS = {
  native: "Official emblems, native",
  endemic: "Official emblems, endemic",
  not_native: "Official emblems, not native",
  cultivated: "Official emblems, cultivated or hybrid",
  mixed: "Official emblems, mixed nativity",
  unresolved: "Official emblems, nativity unresolved",
  none: "No official plant emblem",
  unconfirmed: "Not confirmed",
  vote: "Public vote only",
  conflict: "Sources disagree",
  plant: "Official national plant",
};

const KIND_LABEL = {
  flower: "National flower",
  associated: "Associated flower",
  tree: "National tree",
  plant: "National plant",
  fruit: "National fruit",
  crop: "National crop",
};

function mapClass(country) {
  if (country.status === "official") return country.nativity || "unresolved";
  if (country.status === "national_plant") return "plant";
  if (country.status === "none") return "none";
  if (country.status === "public_vote") return "vote";
  if (country.status === "conflicting" || country.status === "widely_cited") return "conflict";
  return "unconfirmed";
}

function colorFor(country) {
  const key = mapClass(country);
  if (key === "mixed") return "#b8862e";
  return COLORS[key] || COLORS.unconfirmed;
}

function nativityText(value) {
  return {
    native: "Native",
    endemic: "Endemic",
    introduced: "Introduced",
    not_native: "Not native",
    cultivated: "Cultivated hybrid or garden class",
    mixed: "Some native, some not",
    unresolved: "Nativity unresolved",
    not_applicable: "Not applicable",
  }[value] || value;
}

function emblemBlock(item) {
  const regions = (item.native_regions || []).slice(0, 6).join(", ");
  const kind = KIND_LABEL[item.kind] || "National plant";
  const source = item.source
    ? `<p><a href="${item.source.url}" target="_blank" rel="noopener">${item.source.title}</a></p>`
    : "";
  return `
    <div class="flower">
      <p class="meta">${kind}</p>
      <h3>${item.common}</h3>
      <div class="sci">${item.scientific}</div>
      <span class="badge" style="background:${item.nativity === "native" || item.nativity === "endemic" ? "#2f6b45" : item.nativity === "unresolved" ? "#8d8678" : "#a33b32"}">${nativityText(item.nativity)}</span>
      <p>${item.detail || ""}</p>
      ${item.notes ? `<p class="meta">${item.notes}</p>` : ""}
      ${regions ? `<p class="meta">The checklist records a native range that includes: ${regions}</p>` : ""}
      ${item.checklist_url ? `<p><a href="${item.checklist_url}" target="_blank" rel="noopener">Kew checklist record via GBIF</a></p>` : ""}
      ${source}
      ${item.wikipedia && item.wikipedia.includes("wikipedia.org") ? `<p><a href="${item.wikipedia}" target="_blank" rel="noopener">Wikipedia: ${item.common}</a></p>` : ""}
    </div>
  `;
}

function renderPanel(country) {
  const panel = document.getElementById("panel-body");
  const flowers = country.flowers || [];
  const plants = country.plants || [];
  const officialFlowers = country.flower_status === "official" || country.flower_status === "national_plant"
    ? flowers.map(emblemBlock).join("")
    : "";
  const disputedFlowers = country.flower_status === "conflicting" || country.flower_status === "widely_cited" || country.flower_status === "public_vote"
    ? flowers.map((item) => emblemBlock({ ...item, kind: "flower" })).join("").replaceAll("National flower", "Flower named in the disputed or unofficial record")
    : "";
  const otherPlants = plants.map(emblemBlock).join("");
  const popular = country.popular
    ? `<div class="flower"><p class="meta">Widely associated flower, not treated as official</p>${emblemBlock({ ...country.popular, kind: "associated" })}</div>`
    : "";
  const source = country.source
    ? `<p><a href="${country.source.url}" target="_blank" rel="noopener">${country.source.title}</a><br><span class="meta">${country.source.kind || ""}</span></p>`
    : `<p class="meta">No designation source recorded.</p>`;
  panel.innerHTML = `
    <h2>${country.name}</h2>
    <div class="status">${country.status_label}</div>
    ${country.flower_status_label ? `<p class="meta">Flower: ${country.flower_status_label}</p>` : ""}
    ${country.adopted ? `<p class="meta">Flower adopted: ${country.adopted}</p>` : ""}
    ${officialFlowers || disputedFlowers || `<p>No official national flower is recorded for this country in this atlas.</p>`}
    ${otherPlants || `<p>No official national tree or other plant emblem is recorded.</p>`}
    ${popular}
    <p>${country.notes || ""}</p>
    <h3>Flower source</h3>
    ${source}
    <p>
      ${country.wikipedia && country.wikipedia.includes("wikipedia.org") ? `<a href="${country.wikipedia}" target="_blank" rel="noopener">Wikipedia: flower</a> · ` : ""}
      <a href="${country.wikipedia_country}" target="_blank" rel="noopener">Wikipedia: ${country.name}</a>
    </p>
  `;
}

function renderFindings(summary) {
  const remainder = (summary.public_vote || 0) + (summary.conflicting || 0) + (summary.widely_cited || 0);
  document.getElementById("findings").innerHTML = `
    <div class="stat"><b>${summary.countries}</b><span>countries and territories mapped</span></div>
    <div class="stat"><b>${summary.official}</b><span>with an official plant emblem</span></div>
    <div class="stat"><b>${summary.none}</b><span>with no official plant emblem found</span></div>
    <div class="stat"><b>${summary.unconfirmed}</b><span>designation not confirmed</span></div>
    <div class="stat"><b>${remainder}</b><span>public vote, conflicting sources, or widely cited only</span></div>
    <div class="stat"><b>${summary.official_native}</b><span>official emblems native or endemic</span></div>
    <div class="stat"><b>${summary.official_not_native}</b><span>official emblems introduced, cultivated, or mixed</span></div>
    <div class="stat"><b>${summary.official_flowers}</b><span>with an official national flower</span></div>
  `;
}

function renderLegend() {
  const keys = ["native", "not_native", "cultivated", "mixed", "none", "vote", "conflict", "unconfirmed"];
  document.getElementById("legend").innerHTML = keys.map((key) => {
    const color = key === "mixed" ? "#b8862e" : COLORS[key];
    return `<span><i style="background:${color}"></i>${LABELS[key]}</span>`;
  }).join("");
}

function tooltipFor(country) {
  const emblems = country.emblems || [];
  if (emblems.length) {
    const names = emblems.slice(0, 2).map((item) => item.common).join(", ");
    return `${country.name}: ${names}`;
  }
  if (country.popular) return `${country.name}: ${country.popular.common}, not official`;
  return `${country.name}: ${country.status_label}`;
}

async function main() {
  const [atlas, geo] = await Promise.all([
    fetch("data/atlas.json").then((r) => r.json()),
    fetch("data/countries.geojson").then((r) => r.json()),
  ]);
  const byIso = Object.fromEntries(atlas.countries.map((c) => [c.iso3, c]));
  renderFindings(atlas.summary);
  renderLegend();

  const select = document.getElementById("country-select");
  atlas.countries
    .slice()
    .sort((a, b) => a.name.localeCompare(b.name))
    .forEach((country) => {
      const option = document.createElement("option");
      option.value = country.iso3;
      option.textContent = country.name;
      select.appendChild(option);
    });
  select.addEventListener("change", () => {
    const country = byIso[select.value];
    if (country) renderPanel(country);
  });

  const map = L.map("map", { worldCopyJump: true, minZoom: 1 }).setView([18, 10], 2);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap",
    maxZoom: 6,
  }).addTo(map);

  const layer = L.geoJSON(geo, {
    style: (feature) => {
      const iso = feature.properties["ISO3166-1-Alpha-3"];
      const country = byIso[iso];
      return {
        color: "#6f685c",
        weight: 0.6,
        fillColor: country ? colorFor(country) : "#ece7dc",
        fillOpacity: country ? 0.86 : 0.35,
      };
    },
    onEachFeature: (feature, lyr) => {
      const iso = feature.properties["ISO3166-1-Alpha-3"];
      const country = byIso[iso];
      const label = country ? tooltipFor(country) : feature.properties.name;
      lyr.bindTooltip(label, { sticky: true });
      lyr.on("mouseover", () => {
        lyr.setStyle({ weight: 1.6, color: "#1c2416" });
        if (country) renderPanel(country);
      });
      lyr.on("mouseout", () => layer.resetStyle(lyr));
      lyr.on("click", () => {
        if (country) renderPanel(country);
      });
    },
  }).addTo(map);

  layer.eachLayer((lyr) => {
    const node = lyr.getElement();
    const iso = lyr.feature && lyr.feature.properties["ISO3166-1-Alpha-3"];
    if (node && iso) node.setAttribute("data-iso", iso);
  });
}

main().catch((err) => {
  document.getElementById("panel-body").textContent = "The atlas data could not be loaded. Open this page through a local server or GitHub Pages.";
  console.error(err);
});
