PAGE = r"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Catalogue de disques durs</title>
<style>
  :root {
    --bg: #f5f4f0; --panel: #ffffff; --line: #e2dfd7; --text: #1f1e1b; --muted: #6f6b62;
    --accent: #2f5d8a; --accent-soft: #e6eef6; --ok: #2e8b57; --danger: #b3402f;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #1a1a18; --panel: #242421; --line: #3a3934; --text: #ecebe6; --muted: #a09c92;
      --accent: #8ab4dc; --accent-soft: #2b3a49; --ok: #6cc28f; --danger: #e58a7b;
    }
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body { font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; background: var(--bg); color: var(--text); display: flex; }
  button, input { font: inherit; color: inherit; }
  button { cursor: pointer; border: 1px solid var(--line); background: var(--panel); border-radius: 6px; padding: 6px 12px; }
  button:hover { border-color: var(--accent); }
  button.primary { background: var(--accent); border-color: var(--accent); color: var(--bg); font-weight: 600; }
  button.danger:hover { border-color: var(--danger); color: var(--danger); }
  button:disabled { opacity: .5; cursor: default; }
  input[type=text], input[type=search] { border: 1px solid var(--line); background: var(--panel); border-radius: 6px; padding: 7px 10px; }
  input:focus-visible, button:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }

  aside { width: 300px; flex: none; border-right: 1px solid var(--line); background: var(--panel); display: flex; flex-direction: column; min-height: 0; }
  aside h1 { font-size: 16px; margin: 0; padding: 16px 16px 12px; }
  aside h2 { font-size: 11px; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin: 14px 16px 6px; }
  #side { overflow-y: auto; flex: 1; padding-bottom: 12px; }
  .disk { display: flex; gap: 10px; align-items: center; width: 100%; text-align: left; border: 0; border-radius: 0; background: none; padding: 8px 16px; }
  .disk:hover { background: var(--accent-soft); }
  .disk.sel { background: var(--accent-soft); box-shadow: inset 3px 0 0 var(--accent); }
  .dot { width: 9px; height: 9px; border-radius: 50%; flex: none; border: 1.5px solid var(--muted); }
  .dot.on { background: var(--ok); border-color: var(--ok); }
  .disk .n { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .disk .s { font-size: 12px; color: var(--muted); }
  .disk > div { min-width: 0; }
  .newvol { margin: 6px 16px; padding: 10px; border: 1px dashed var(--line); border-radius: 8px; }
  .newvol .n { font-weight: 600; word-break: break-word; }
  .newvol .s { font-size: 12px; color: var(--muted); margin-bottom: 8px; }
  .empty { color: var(--muted); padding: 4px 16px; font-size: 13px; }
  aside footer { border-top: 1px solid var(--line); padding: 12px 16px; display: flex; flex-direction: column; gap: 8px; }
  aside footer form { display: flex; gap: 6px; }
  aside footer input { flex: 1; min-width: 0; }
  aside footer label { font-size: 12px; color: var(--muted); }

  main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  #top { padding: 14px 20px; border-bottom: 1px solid var(--line); display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
  #q { flex: 1; min-width: 200px; }
  #top label { color: var(--muted); white-space: nowrap; }
  #scanbar { padding: 10px 20px; background: var(--accent-soft); border-bottom: 1px solid var(--line); display: none; gap: 12px; align-items: center; }
  #scanbar .t { flex: 1; min-width: 0; }
  #scanbar .c { font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  #content { flex: 1; overflow: auto; padding: 18px 20px 30px; }
  .head { display: flex; gap: 12px; align-items: flex-start; flex-wrap: wrap; margin-bottom: 14px; }
  .head .info { flex: 1; min-width: 220px; }
  .head h2 { margin: 0 0 2px; font-size: 20px; word-break: break-word; }
  .head .meta { color: var(--muted); font-size: 13px; }
  .head .acts { display: flex; gap: 8px; flex-wrap: wrap; }
  .crumbs { margin-bottom: 10px; display: flex; flex-wrap: wrap; gap: 2px; align-items: center; }
  .crumbs button { border: 0; background: none; padding: 2px 6px; color: var(--accent); }
  .crumbs button:hover { text-decoration: underline; }
  .crumbs span { color: var(--muted); }
  table { width: 100%; border-collapse: collapse; background: var(--panel); border: 1px solid var(--line); border-radius: 8px; }
  th, td { padding: 7px 12px; text-align: left; border-bottom: 1px solid var(--line); }
  tr:last-child td { border-bottom: 0; }
  th { font-size: 12px; color: var(--muted); font-weight: 600; white-space: nowrap; user-select: none; }
  th.sortable { cursor: pointer; }
  th.sortable:hover { color: var(--text); }
  td.num, th.num { text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }
  td.date { white-space: nowrap; color: var(--muted); font-variant-numeric: tabular-nums; }
  td.name { word-break: break-word; }
  td.where { color: var(--muted); font-size: 13px; word-break: break-word; }
  tr.dir { cursor: pointer; }
  tr.dir:hover td { background: var(--accent-soft); }
  tr.dir td.name { font-weight: 600; }
  .ico { display: inline-block; width: 1.5em; color: var(--muted); }
  .note { color: var(--muted); margin: 10px 0; }
  .welcome { max-width: 560px; margin: 40px auto; color: var(--muted); }
  .welcome h2 { color: var(--text); }
  #toast { position: fixed; bottom: 18px; left: 50%; transform: translateX(-50%); background: var(--text); color: var(--bg); padding: 8px 16px; border-radius: 8px; display: none; max-width: 80vw; }
  .label { background: #fff; color: #000; border: 1px solid var(--line); border-radius: 10px; padding: 24px; max-width: 420px; text-align: center; }
  .label h3 { margin: 0 0 4px; font-size: 22px; word-break: break-word; }
  .label .sub { font-size: 13px; margin-bottom: 12px; }
  .label svg { width: 100%; height: auto; display: block; }
  .label .hint { font-size: 12px; margin-top: 10px; }
  .labelacts { display: flex; gap: 8px; margin: 0 0 16px; }
  @media print {
    aside, #top, #scanbar, #toast, .noprint { display: none !important; }
    body { background: #fff; display: block; }
    #content { padding: 0; overflow: visible; }
    .label { border: 0; margin: 0 auto; }
  }
  @media (max-width: 760px) { body { flex-direction: column; } aside { width: auto; max-height: 45vh; border-right: 0; border-bottom: 1px solid var(--line); } }
</style>
</head>
<body>
<aside>
  <h1>Catalogue de disques durs</h1>
  <div id="side"></div>
  <footer>
    <label for="custom">Cataloguer un autre emplacement (dossier, lecteur réseau)</label>
    <form id="customform">
      <input type="text" id="custom" placeholder="Chemin complet du dossier" autocomplete="off">
      <button type="submit">Analyser</button>
    </form>
    <button id="quit">Quitter le logiciel</button>
  </footer>
</aside>
<main>
  <div id="top">
    <input type="search" id="q" placeholder="Rechercher un dossier ou un fichier sur tous les disques…" autocomplete="off">
    <label><input type="checkbox" id="dirsonly"> Dossiers uniquement</label>
  </div>
  <div id="scanbar">
    <div class="t"><div id="scantitle"></div><div class="c" id="scancur"></div></div>
    <button id="scancancel">Annuler</button>
  </div>
  <div id="content"></div>
</main>
<div id="toast" role="status"></div>
<script src="/qrcode.js"></script>
<script>
const TOKEN = "__TOKEN__";
const $ = id => document.getElementById(id);
let state = { disks: [], new_volumes: [], scan: {} };
let view = { disk: null, parent: 0, search: "" };
let sort = { key: "name", dir: 1 };
let listing = null;
let wasRunning = false;

function el(tag, props, ...kids) {
  const e = document.createElement(tag);
  for (const k in props || {}) {
    if (k === "class") e.className = props[k];
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), props[k]);
    else e[k] = props[k];
  }
  for (const kid of kids) if (kid != null) e.append(kid);
  return e;
}

async function api(path, body) {
  const opt = { headers: { "X-Token": TOKEN } };
  if (body !== undefined) {
    opt.method = "POST";
    opt.headers["Content-Type"] = "application/json";
    opt.body = JSON.stringify(body);
  }
  const r = await fetch(path, opt);
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || "Erreur");
  return data;
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.style.display = "block";
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.style.display = "none", 4500);
}

function fmtSize(n) {
  if (n == null) return "—";
  const units = ["octets", "Ko", "Mo", "Go", "To"];
  let i = 0;
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
  return (i === 0 ? n : n.toLocaleString("fr-FR", { maximumFractionDigits: n < 10 ? 2 : 1 })) + " " + units[i];
}
function fmtDate(t) {
  if (!t) return "—";
  return new Date(t * 1000).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });
}
function fmtCount(n) { return (n || 0).toLocaleString("fr-FR"); }

function renderSide() {
  const side = $("side");
  side.replaceChildren();
  if (state.new_volumes.length) {
    side.append(el("h2", {}, "Nouveaux disques détectés"));
    for (const v of state.new_volumes) {
      side.append(el("div", { class: "newvol" },
        el("div", { class: "n" }, v.label),
        el("div", { class: "s" }, v.path + " · " + fmtSize(v.total)),
        el("button", { class: "primary", disabled: !!state.scan.running, onclick: () => scan(v.path) }, "Ajouter au catalogue")));
    }
  }
  side.append(el("h2", {}, "Mes disques"));
  if (!state.disks.length) side.append(el("div", { class: "empty" }, "Aucun disque catalogué pour l'instant."));
  for (const d of state.disks) {
    side.append(el("button", {
        class: "disk" + (view.disk === d.id && !view.search ? " sel" : ""),
        onclick: () => openDisk(d.id, 0)
      },
      el("span", { class: "dot" + (d.connected_path ? " on" : ""), title: d.connected_path ? "Branché" : "Non branché" }),
      el("div", {},
        el("div", { class: "n" }, d.name),
        el("div", { class: "s" }, (d.connected_path ? "Branché · " : "") + (d.last_scan ? fmtSize(d.used) + " · mis à jour le " + fmtDate(d.last_scan).slice(0, 10) : "jamais analysé")))));
  }
}

function renderScan() {
  const s = state.scan, bar = $("scanbar");
  bar.style.display = s.running ? "flex" : "none";
  if (s.running) {
    $("scantitle").textContent = "Analyse de « " + s.name + " » en cours — " + fmtCount(s.files) + " fichiers";
    $("scancur").textContent = s.current || "";
  }
  if (wasRunning && !s.running) {
    if (s.error) toast("Analyse interrompue : " + s.error);
    else if (s.cancelled) toast("Analyse annulée, l'ancien contenu est conservé.");
    else if (s.done) {
      toast("« " + s.name + " » est à jour : " + fmtCount(s.files) + " fichiers.");
      if (s.disk_id) openDisk(s.disk_id, 0);
    }
  }
  wasRunning = !!s.running;
}

async function refresh() {
  try {
    state = await api("/api/state");
  } catch (e) { return; }
  renderSide();
  renderScan();
  if (view.label) return;
  if (!view.search && !listing) renderContent();
  else if (!view.search) renderHead();
}

async function scan(path) {
  try {
    await api("/api/scan", { path });
    wasRunning = true;
    await refresh();
  } catch (e) { toast(e.message); }
}

async function openDisk(id, parent) {
  view = { disk: id, parent: parent || 0, search: "" };
  $("q").value = "";
  try {
    listing = await api("/api/browse?disk=" + id + "&parent=" + view.parent);
  } catch (e) { listing = null; toast(e.message); }
  renderSide();
  renderContent();
}

function currentDisk() { return state.disks.find(d => d.id === view.disk); }

function headNode(d) {
  const busy = !!state.scan.running;
  const meta = [];
  if (d.total) meta.push("Capacité " + fmtSize(d.total) + (d.free != null ? " · " + fmtSize(d.free) + " libres" : ""));
  if (d.last_scan) meta.push(fmtCount(d.nfiles) + " fichiers · " + fmtSize(d.used) + " catalogués");
  const lines = [el("div", { class: "meta" }, meta.join(" — ") || "Pas encore analysé")];
  lines.push(el("div", { class: "meta" },
    d.last_scan ? "Dernière mise à jour du catalogue : " + fmtDate(d.last_scan) : "",
    d.errors ? " · " + fmtCount(d.errors) + " élément(s) illisible(s) ignoré(s)" : ""));
  lines.push(el("div", { class: "meta" }, d.connected_path ? "Branché sur " + d.connected_path : "Non branché — consultation du dernier contenu connu"));
  return el("div", { class: "head", id: "head" },
    el("div", { class: "info" }, el("h2", {}, d.name), ...lines),
    el("div", { class: "acts" },
      el("button", { class: "primary", disabled: busy || !d.connected_path, title: d.connected_path ? "" : "Branchez le disque pour le mettre à jour", onclick: () => scan(d.connected_path) }, "Mettre à jour"),
      el("button", { disabled: !d.last_scan, onclick: () => showLabel(d) }, "Étiquette QR"),
      el("button", { onclick: () => renameDisk(d) }, "Renommer"),
      el("button", { class: "danger", disabled: busy, onclick: () => deleteDisk(d) }, "Retirer du catalogue")));
}

function renderHead() {
  const d = currentDisk(), old = $("head");
  if (d && old) old.replaceWith(headNode(d));
}

function sortedEntries() {
  const list = listing.entries.slice();
  const k = sort.key;
  list.sort((a, b) => {
    if (a.is_dir !== b.is_dir) return b.is_dir - a.is_dir;
    const c = k === "name" ? a.name.localeCompare(b.name, "fr", { numeric: true, sensitivity: "base" }) : (a[k] || 0) - (b[k] || 0);
    return c * sort.dir;
  });
  return list;
}

function th(label, key, cls) {
  const arrow = sort.key === key ? (sort.dir > 0 ? " ▲" : " ▼") : "";
  return el("th", { class: "sortable " + (cls || ""), onclick: () => {
    sort = { key, dir: sort.key === key ? -sort.dir : (key === "name" ? 1 : -1) };
    renderContent();
  } }, label + arrow);
}

function renderContent() {
  const c = $("content");
  if (view.search) return;
  const d = currentDisk();
  if (!d) {
    listing = null;
    c.replaceChildren(el("div", { class: "welcome" },
      el("h2", {}, "Bienvenue"),
      el("p", {}, "Branchez un disque dur : il apparaît à gauche sous « Nouveaux disques détectés ». Cliquez sur « Ajouter au catalogue » pour enregistrer son contenu."),
      el("p", {}, "Une fois catalogué, vous pouvez parcourir son contenu et le retrouver par la recherche même lorsqu'il est débranché. Rebranchez-le et cliquez sur « Mettre à jour » pour actualiser le catalogue.")));
    return;
  }
  const nodes = [headNode(d)];
  if (listing) {
    const crumbs = el("div", { class: "crumbs" }, el("button", { onclick: () => openDisk(d.id, 0) }, d.name));
    for (const p of listing.path) {
      crumbs.append(el("span", {}, "›"), el("button", { onclick: () => openDisk(d.id, p.id) }, p.name));
    }
    nodes.push(crumbs);
    if (!listing.entries.length) {
      nodes.push(el("div", { class: "note" }, d.last_scan ? "Ce dossier est vide." : "Ce disque n'a pas encore été analysé."));
    } else {
      const body = el("tbody");
      for (const e of sortedEntries()) {
        const tr = el("tr", e.is_dir ? { class: "dir", tabIndex: 0, onclick: () => openDisk(d.id, e.id), onkeydown: ev => { if (ev.key === "Enter") openDisk(d.id, e.id); } } : {},
          el("td", { class: "name" }, el("span", { class: "ico" }, e.is_dir ? "📁" : "·"), e.name),
          el("td", { class: "date" }, fmtDate(e.mtime)),
          el("td", { class: "num" }, fmtSize(e.size)),
          el("td", { class: "num" }, e.is_dir ? fmtCount(e.nfiles) : ""));
        body.append(tr);
      }
      nodes.push(el("table", {},
        el("thead", {}, el("tr", {}, th("Nom", "name"), th("Dernière modification", "mtime"), th("Taille", "size", "num"), th("Fichiers", "nfiles", "num"))),
        body));
      if (listing.truncated) nodes.push(el("div", { class: "note" }, "Seuls les 5 000 premiers éléments sont affichés."));
    }
  }
  c.replaceChildren(...nodes);
}

// Texte contenu dans le QR code : lisible par n'importe quel téléphone, sans
// connexion. Limité en longueur pour que le code reste facile à scanner.
function labelText(d, entries) {
  const MAX = 900, enc = new TextEncoder();
  const dirs = entries.filter(e => e.is_dir).sort((a, b) => b.size - a.size);
  const loose = entries.length - dirs.length;
  let text = d.name + "\n" + fmtSize(d.used) + " · " + fmtCount(d.nfiles) + " fichiers\nCatalogue du " + fmtDate(d.last_scan).slice(0, 10) + "\n";
  let shown = 0;
  for (const e of dirs) {
    const line = "\n" + e.name + " : " + fmtSize(e.size);
    if (enc.encode(text + line).length > MAX) break;
    text += line;
    shown++;
  }
  if (shown < dirs.length) text += "\n… et " + (dirs.length - shown) + " autre(s) dossier(s)";
  if (loose) text += "\n+ " + fmtCount(loose) + " fichier(s) à la racine";
  return { text, shown, total: dirs.length };
}

async function showLabel(d) {
  let root;
  try { root = await api("/api/browse?disk=" + d.id + "&parent=0"); }
  catch (e) { toast(e.message); return; }
  const info = labelText(d, root.entries);
  qrcode.stringToBytes = qrcode.stringToBytesFuncs["UTF-8"];
  const qr = qrcode(0, "L");
  qr.addData(info.text);
  qr.make();
  const box = el("div", {});
  box.innerHTML = qr.createSvgTag({ cellSize: 4, margin: 8, scalable: true });
  listing = null;
  view = { disk: d.id, parent: 0, search: "", label: true };
  $("content").replaceChildren(
    el("div", { class: "labelacts noprint" },
      el("button", { onclick: () => openDisk(d.id, 0) }, "‹ Retour"),
      el("button", { class: "primary", onclick: () => window.print() }, "Imprimer l'étiquette")),
    el("div", { class: "label" },
      el("h3", {}, d.name),
      el("div", { class: "sub" }, fmtSize(d.used) + " · catalogue du " + fmtDate(d.last_scan).slice(0, 10)),
      box,
      el("div", { class: "hint" }, "Scannez avec l'appareil photo du téléphone pour voir le contenu.")),
    el("p", { class: "note noprint" }, "Le QR code contient le nom du disque et ses dossiers principaux avec leur taille" +
      (info.shown < info.total ? " (les " + info.shown + " plus gros sur " + info.total + ")" : "") +
      ", tels qu'ils étaient à la dernière mise à jour. Réimprimez l'étiquette si le contenu change beaucoup."));
}

async function renameDisk(d) {
  const name = prompt("Nom du disque dans le catalogue :", d.name);
  if (!name || !name.trim()) return;
  try { await api("/api/rename", { disk: d.id, name }); await refresh(); renderContent(); }
  catch (e) { toast(e.message); }
}

async function deleteDisk(d) {
  if (!confirm("Retirer « " + d.name + " » du catalogue ?\n\nLe contenu du disque lui-même n'est pas touché.")) return;
  try {
    await api("/api/delete", { disk: d.id });
    view = { disk: null, parent: 0, search: "" };
    listing = null;
    await refresh();
    renderContent();
  } catch (e) { toast(e.message); }
}

let searchTimer;
function onSearch() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(runSearch, 250);
}
async function runSearch() {
  const text = $("q").value.trim();
  if (!text) {
    view.search = "";
    renderSide();
    if (view.disk) openDisk(view.disk, view.parent); else renderContent();
    return;
  }
  view.search = text;
  view.label = false;
  renderSide();
  let data;
  try { data = await api("/api/search?q=" + encodeURIComponent(text) + "&dirs=" + ($("dirsonly").checked ? 1 : 0)); }
  catch (e) { toast(e.message); return; }
  if (view.search !== text) return;
  const c = $("content");
  const nodes = [el("div", { class: "head" }, el("div", { class: "info" },
    el("h2", {}, "Résultats pour « " + text + " »"),
    el("div", { class: "meta" }, data.results.length ? fmtCount(data.results.length) + " résultat(s)" + (data.truncated ? " — affinez la recherche pour en voir davantage" : "") : "Aucun résultat dans le catalogue.")))];
  if (data.results.length) {
    const body = el("tbody");
    for (const r of data.results) {
      const target = r.is_dir ? r.id : r.parent_id;
      body.append(el("tr", { class: "dir", tabIndex: 0, title: "Ouvrir l'emplacement", onclick: () => openDisk(r.disk_id, target), onkeydown: ev => { if (ev.key === "Enter") openDisk(r.disk_id, target); } },
        el("td", { class: "name" }, el("span", { class: "ico" }, r.is_dir ? "📁" : "·"), r.name),
        el("td", { class: "where" }, el("strong", {}, r.disk), r.folder ? " › " + r.folder.replaceAll(" / ", " › ") : ""),
        el("td", { class: "date" }, fmtDate(r.mtime)),
        el("td", { class: "num" }, fmtSize(r.size))));
    }
    nodes.push(el("table", {},
      el("thead", {}, el("tr", {}, el("th", {}, "Nom"), el("th", {}, "Disque et emplacement"), el("th", {}, "Dernière modification"), el("th", { class: "num" }, "Taille"))),
      body));
  }
  c.replaceChildren(...nodes);
}

$("q").addEventListener("input", onSearch);
$("dirsonly").addEventListener("change", runSearch);
$("scancancel").addEventListener("click", () => api("/api/scan/cancel", {}).catch(e => toast(e.message)));
$("customform").addEventListener("submit", ev => {
  ev.preventDefault();
  const p = $("custom").value.trim();
  if (p) { scan(p); $("custom").value = ""; }
});
$("quit").addEventListener("click", async () => {
  if (state.scan.running && !confirm("Une analyse est en cours. Quitter quand même ?")) return;
  try { await api("/api/quit", {}); } catch (e) {}
  clearInterval(poll);
  document.body.replaceChildren(el("div", { class: "welcome" }, el("h2", {}, "Logiciel fermé"), el("p", {}, "Vous pouvez fermer cet onglet.")));
});

const poll = setInterval(refresh, 2000);
refresh();
</script>
</body>
</html>
"""
