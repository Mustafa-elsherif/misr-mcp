// Misr's page: the map, a governorate's card, sunlight against power, a roof, and a recorded session.
const NS = "http://www.w3.org/2000/svg";
const $ = (id) => document.getElementById(id);
const svg = (tag, attrs = {}, text) => {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  if (text !== undefined) el.textContent = text;
  return el;
};
const make = (tag, cls, text) => {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text !== undefined) el.textContent = text;
  return el;
};
const fmt = (n, d = 0) => n.toLocaleString("en-US", { maximumFractionDigits: d, minimumFractionDigits: d });
const MONTHS = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"];

// One hue, sand to burnt orange, for output per kWp.
const RAMP = ["#f3dfb4", "#ebc382", "#dfa155", "#c9801c", "#a45e12", "#7a400b"];
const BREAKS = [1600, 1650, 1700, 1750, 1800];
const shade = (v) => RAMP[BREAKS.filter((b) => v >= b).length];

const [data, map, session] = await Promise.all(["data.json", "map.json", "session.json"].map((u) => fetch(u).then((r) => r.json())));
const rows = data.governorates;
const byIso = Object.fromEntries(rows.map((r) => [r.iso, r]));
const weighted = rows.reduce((s, r) => s + r.heat_loss * r.population, 0) / data.population;
$("f-national").textContent = fmt(data.kwh_per_kwp_population_weighted);
$("f-heat").textContent = `${fmt(100 * weighted, 1)}%`;

const sorted = [...rows].sort((a, b) => a.name.localeCompare(b.name));
for (const sel of [$("gov"), $("r-gov")]) {
  sel.replaceChildren(...sorted.map((r) => { const o = make("option", "", `${r.name} · ${r.name_ar}`); o.value = r.iso; return o; }));
}

function drawMap() {
  const s = $("map");
  s.setAttribute("viewBox", `0 0 ${map.width} ${map.height}`);
  const g = [];
  for (const [iso, d] of Object.entries(map.shapes)) {
    const r = byIso[iso];
    const p = svg("path", { d, fill: shade(r.kwh_per_kwp), "data-iso": iso, tabindex: "0", role: "button", "aria-label": `${r.name}, ${fmt(r.kwh_per_kwp)} kWh per kWp` });
    p.append(svg("title", {}, `${r.name} · ${fmt(r.kwh_per_kwp)} kWh/kWp`));
    p.addEventListener("click", () => choose(iso));
    p.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); choose(iso); } });
    g.push(p);
  }
  for (const [iso, [x, y]] of Object.entries(map.points)) g.push(svg("circle", { cx: x, cy: y, r: 2.6, "data-iso": iso }));
  s.replaceChildren(s.querySelector("desc"), ...g);
  const labels = ["< 1,600", "1,600", "1,650", "1,700", "1,750", "≥ 1,800"];
  $("scale").replaceChildren(make("span", "", "kWh per kWp a year"), ...RAMP.map((c, i) => {
    const span = make("span");
    const sw = make("i");
    sw.style.background = c;
    span.append(sw, document.createTextNode(` ${labels[i]}`));
    return span;
  }));
}

function months(r) {
  const s = $("c-months");
  const max = Math.max(...r.monthly);
  const g = r.monthly.map((v, i) => {
    const h = (v / max) * 78;
    const bar = svg("rect", { x: 6 + i * 24, y: 86 - h, width: 18, height: h, rx: 2, fill: "#c9801c" });
    bar.append(svg("title", {}, `${fmt(v)} kWh, heat ${fmt(100 * r.monthly_heat_loss[i], 1)}%`));
    return bar;
  });
  MONTHS.forEach((m, i) => g.push(svg("text", { x: 15 + i * 24, y: 102, "text-anchor": "middle" }, m)));
  s.replaceChildren(s.querySelector("desc"), ...g);
}

function choose(iso) {
  const r = byIso[iso];
  $("gov").value = iso;
  document.querySelectorAll("#map path").forEach((p) => p.classList.toggle("on", p.dataset.iso === iso));
  $("c-name").textContent = `${r.name} · ${r.name_ar}`;
  $("c-kwh").textContent = fmt(r.kwh_per_kwp);
  $("c-line").textContent = `${fmt(r.kwh_per_kwp_range[0])} to ${fmt(r.kwh_per_kwp_range[1])} over 2020–2024. Heat costs ${fmt(100 * r.heat_loss, 1)}%, ${fmt(100 * r.monthly_heat_loss[6], 1)}% in July. ${fmt(r.population)} people. Best tilt ${r.best_tilt}°, facing south.`;
  months(r);
}

function scatter() {
  const s = $("scatter");
  const W = 640, H = 380, L = 60, R = 20, T = 16, B = 46;
  const xs = (v) => L + ((v - 1900) / (2420 - 1900)) * (W - L - R);
  const ys = (v) => T + (1 - (v - 1540) / (1900 - 1540)) * (H - T - B);
  const g = [];
  for (let v = 1600; v <= 1900; v += 100) {
    g.push(svg("line", { x1: L, x2: W - R, y1: ys(v), y2: ys(v), stroke: "#e4d4b6" }));
    g.push(svg("text", { x: L - 8, y: ys(v) + 4, "text-anchor": "end" }, fmt(v)));
  }
  for (let v = 2000; v <= 2400; v += 100) {
    g.push(svg("line", { x1: xs(v), x2: xs(v), y1: T, y2: H - B, stroke: "#e4d4b6" }));
    g.push(svg("text", { x: xs(v), y: H - B + 18, "text-anchor": "middle" }, fmt(v)));
  }
  g.push(svg("text", { x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle" }, "sunlight on the ground, kWh/m² a year"));
  g.push(svg("text", { x: 14, y: T, transform: `rotate(-90 14 ${T})`, "text-anchor": "end" }, "kWh per kWp a year"));
  // Least-squares line, so the eye can see who sits above and below it.
  const n = rows.length, mx = rows.reduce((s, r) => s + r.ghi_kwh_m2, 0) / n, my = rows.reduce((s, r) => s + r.kwh_per_kwp, 0) / n;
  const k = rows.reduce((s, r) => s + (r.ghi_kwh_m2 - mx) * (r.kwh_per_kwp - my), 0) / rows.reduce((s, r) => s + (r.ghi_kwh_m2 - mx) ** 2, 0);
  g.push(svg("line", { x1: xs(1920), y1: ys(my + k * (1920 - mx)), x2: xs(2400), y2: ys(my + k * (2400 - mx)), stroke: "#6b5646", "stroke-dasharray": "5 4" }));
  for (const r of rows) {
    const c = svg("circle", { cx: xs(r.ghi_kwh_m2), cy: ys(r.kwh_per_kwp), r: 3 + Math.sqrt(r.population / 1e6) * 2.2, fill: shade(r.kwh_per_kwp), stroke: "#33241a", "stroke-width": 1, "fill-opacity": 0.92 });
    c.append(svg("title", {}, `${r.name}: ${fmt(r.ghi_kwh_m2)} kWh/m², ${fmt(r.kwh_per_kwp)} kWh/kWp, heat ${fmt(100 * r.heat_loss, 1)}%`));
    g.push(c);
  }
  const lab = (iso, text, dx, dy, anchor = "start") => {
    const r = byIso[iso];
    g.push(svg("text", { class: "lab", x: xs(r.ghi_kwh_m2) + dx, y: ys(r.kwh_per_kwp) + dy, "text-anchor": anchor }, text));
  };
  lab("EG-ASN", "Aswan, the sunniest", 0, 30, "middle");
  lab("EG-WAD", "New Valley", 0, -16, "middle");
  lab("EG-JS", "South Sinai", -10, -6, "end");
  lab("EG-C", "Cairo", 10, 4);
  lab("EG-ALX", "Alexandria", 10, 4);
  s.replaceChildren(s.querySelector("desc"), ...g);
}

function roof() {
  const r = byIso[$("r-gov").value];
  const kwp = Number($("r-kwp").value), tilt = Number($("r-tilt").value), face = $("r-face").value;
  const key = tilt === 0 ? "south 0" : `${face} ${tilt}`;
  const kwh = r.settings[key] * kwp;
  const best = r.settings[`south ${r.best_tilt}`] * kwp;
  const out = $("r-out");
  out.replaceChildren(
    document.createTextNode(`${fmt(kwp)} kWp ${tilt === 0 ? "laid flat" : `facing ${face} at ${tilt}°`} in ${r.name} makes about `),
    make("b", "", fmt(Math.round(kwh / 10) * 10)),
    document.createTextNode(` kWh a year, ${kwh >= best - 0.5 ? "the best this roof can do" : `${fmt(100 * (1 - kwh / best), 1)}% less than facing south at ${r.best_tilt}°`}. Before dust and shade.`),
  );
}

function sessionView() {
  $("session").replaceChildren(...session.map((step) => {
    const li = make("li", step.reply?.result?.isError ? "err" : "");
    li.append(make("h3", "", step.title));
    const req = step.request.method === "tools/call" ? { tool: step.request.params.name, arguments: step.request.params.arguments } : { method: step.request.method };
    li.append(make("pre", "req", `→ ${JSON.stringify(req)}`));
    const res = step.reply.result;
    let shown = res.structuredContent ?? { protocolVersion: res.protocolVersion, serverInfo: res.serverInfo };
    if (shown.kwh_by_month) shown = { ...shown, kwh_by_month: "…12 months…", source: "…", limits: "…" };
    li.append(make("pre", "rep", `← ${JSON.stringify(shown, null, 1)}`));
    return li;
  }));
}

drawMap();
choose("EG-ASN");
scatter();
$("r-gov").value = "EG-C";
roof();
sessionView();
$("gov").addEventListener("change", (e) => choose(e.target.value));
for (const id of ["r-gov", "r-kwp", "r-face", "r-tilt"]) $(id).addEventListener("change", roof);
