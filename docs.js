// Renders the generated Markdown in docs/ so the site and repository share one text.
const DOCS = ["methodology", "data_dictionary", "sources", "limitations"];
const cache = {};
const esc = (v) => v.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function inline(text, doc) {
  return esc(text)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, label, url) => `<a href="${url.startsWith("#") ? `#${doc}/${url.slice(1)}` : url}">${label}</a>`)
    .replace(/(^|[\s(])(https?:\/\/[^\s<]+)/g, '$1<a href="$2">$2</a>')
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
    .replace(/\*([^*]+)\*/g, "<i>$1</i>");
}

function render(md, doc) {
  const lines = md.replace(/<!--.*?-->/g, "").split("\n");
  const out = [];
  const cells = (l) => l.trim().slice(1, -1).split(/(?<!\\)\|/).map((c) => inline(c.trim().replace(/\\\|/g, "|"), doc));
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    let m;
    if (!line.trim()) continue;
    if (line.startsWith("```")) {
      const code = [];
      while (++i < lines.length && !lines[i].startsWith("```")) code.push(lines[i]);
      out.push(`<pre><code>${esc(code.join("\n"))}</code></pre>`);
    } else if ((m = line.match(/^(#{1,4}) (.*)/))) {
      out.push(`<h${m[1].length} id="${esc(m[2].toLowerCase())}">${inline(m[2], doc)}</h${m[1].length}>`);
    } else if (line.startsWith("|")) {
      const head = cells(line).map((c) => `<th>${c}</th>`).join("");
      const rows = [];
      for (i += 2; i < lines.length && lines[i].startsWith("|"); i++) rows.push(`<tr>${cells(lines[i]).map((c) => `<td>${c}</td>`).join("")}</tr>`);
      i--;
      out.push(`<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${rows.join("")}</tbody></table></div>`);
    } else if (/^(- |\d+\. )/.test(line)) {
      const tag = line.startsWith("-") ? "ul" : "ol";
      const items = [];
      for (; i < lines.length && /^(- |\d+\. )/.test(lines[i]); i++) items.push(`<li>${inline(lines[i].replace(/^(- |\d+\. )/, ""), doc)}</li>`);
      i--;
      out.push(`<${tag}>${items.join("")}</${tag}>`);
    } else {
      out.push(`<p>${inline(line, doc)}</p>`);
    }
  }
  return out.join("\n");
}

async function showAudit() {
  const box = document.getElementById("audit");
  if (!box) return;
  const pct = (n, total) => Math.round((100 * n) / total);
  const line = (native, total) => `${native} of ${total} (${pct(native, total)}%)`;
  try {
    const res = await fetch("data/processed/summary.json");
    if (!res.ok) throw new Error(res.status);
    const a = (await res.json()).audit;
    box.innerHTML = `
    <p>This is an audit of how far checking has got. Records with a findable instrument or government page are not a random sample of emblems. States with searchable gazettes may differ from those without.</p>
    <div class="pair">
      <section class="figure-panel checked">
        <p class="figure-kicker">Designated</p>
        <p class="big">${a.designated_countries} countries</p>
        <p class="sub">${a.designated_records} designated records. The instrument itself was read for ${a.designated_countries_instrument}. Guatemala and Taiwan rest on a government page describing an instrument. Native or endemic: ${line(a.designated_native_records, a.designated_records)}.</p>
        <p class="sub">Unique country-taxon pairs: ${line(a.designated_unique_native, a.designated_unique_taxa)}. Species-level records: ${line(a.designated_species_native, a.designated_species_records)}.</p>
      </section>
      <section class="figure-panel unchecked">
        <p class="figure-kicker">Still only a report or a recognition</p>
        <p class="big">${a.recognised_records + a.reported_records} records</p>
        <p class="sub">${a.recognised_records} recognised on a government page. ${a.reported_records} reported only by Lim et al. (2013).</p>
        <p class="sub">${a.recognised_countries} countries have recognition and no instrument. ${a.reported_countries} rest entirely on Lim et al.</p>
      </section>
    </div>
    <p>One taxon can appear under several titles. Paraguay’s <i>Acrocomia totai</i> is recorded as flower, plant and fruit, and Argentina’s ceibo is recorded as flower and tree. After repeated country-taxon pairs are removed, the records whose government or legal page was read are native or endemic in ${line(a.documents_read_unique_native, a.documents_read_unique_taxa)}. The Lim-only reports are native or endemic in ${line(a.reported_unique_native, a.reported_unique_taxa)}. Those two shares describe the audit so far. They are not a contrast between two kinds of emblem.</p>
    <p>A genus counts as native if any species is native. Among records whose page was read, the species-level result is ${line(a.documents_read_species_native, a.documents_read_species_records)}. Among designated records alone, it is ${line(a.designated_species_native, a.designated_species_records)}. Singapore’s orchid is a grex, so it is outside that species count. Including the grex gives 32 of 39.</p>`;
  } catch (err) {
    box.textContent = "The audit figures could not be loaded.";
    console.error(err);
  }
}

async function showReport() {
  const main = document.getElementById("report");
  try {
    const res = await fetch("docs/report.md");
    if (!res.ok) throw new Error(res.status);
    main.innerHTML = render(await res.text(), "report").replace(/<h1(\s|>)/, "<h2$1").replace("</h1>", "</h2>");
    const target = location.hash && document.getElementById(location.hash.slice(1));
    if (target) target.scrollIntoView({ behavior: "instant" });
  } catch (err) {
    main.textContent = "The report could not be loaded.";
    console.error(err);
  }
}

async function show() {
  if (document.getElementById("report")) {
    await showAudit();
    return showReport();
  }
  const [name, anchor] = decodeURIComponent(location.hash.slice(1)).split("/");
  const doc = DOCS.includes(name) ? name : "methodology";
  const main = document.getElementById("doc");
  document.querySelectorAll(".doc-nav a").forEach((a) => {
    if (a.hash === `#${doc}`) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  try {
    if (!cache[doc]) {
      const res = await fetch(`docs/${doc}.md`);
      if (!res.ok) throw new Error(res.status);
      cache[doc] = render(await res.text(), doc);
    }
    main.innerHTML = cache[doc];
    document.title = `${main.querySelector("h1").textContent} · National Plants Atlas`;
    const target = anchor && document.getElementById(anchor);
    if (target) target.scrollIntoView({ behavior: "instant" });
    else window.scrollTo({ top: 0, behavior: "instant" });
  } catch (err) {
    main.textContent = "This document could not be loaded.";
    console.error(err);
  }
}
window.addEventListener("hashchange", show);
show();
