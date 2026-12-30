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
  if (document.getElementById("report")) return showReport();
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
