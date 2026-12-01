import "./base.css";
import "./style.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { Playback, reducedMotion } from "./playback";
import { downloadJson } from "./export";

interface Case {
  month: string; column: string; s: number; q: string; rows: number; c: number;
  w_int: number; w_dfe: number; w_patch: number; lt_c: number; exceptions: number;
  INT: number; DFE: number; PATCH: number;
}
interface Pick { month: string; column: string; q: string; s: number }

const PREFS_KEY = "study-081-case";
const SAVED: Pick = { month: "2022-03", column: "Tip", q: "0.9", s: 4 };
const MONTH_NAMES: Record<string, string> = { "2022-02": "February 2022", "2022-03": "March 2022", "2022-04": "April 2022", "2022-05": "May 2022", "2022-06": "June 2022" };

const $ = <T extends HTMLElement>(sel: string) => document.querySelector<T>(sel)!;
const status = $("#status");
const errorBox = $("#error");
const app = $("#app");

let cases: Case[] = [];
let data: StudyData;
let pick: Pick = { ...SAVED };
let pinned: Case | null = null;

const fmt = (x: number) => x.toFixed(2);
const key = (p: Pick) => `${p.month}|${p.column}|${p.s}|${p.q}`;
const find = (p: Pick) => cases.find((c) => key(c) === key(p));
const uniq = <T,>(xs: T[]) => [...new Set(xs)];
const qLabel = (q: string) => `${q} quantile`;

function fillClaims(): void {
  const byId = new Map(data.claims.map((c) => [c.id, c.text]));
  document.querySelectorAll<HTMLElement>("[data-claim]").forEach((el) => { el.textContent = byId.get(el.dataset.claim!) ?? ""; });
  const list = $("#claim-list");
  list.replaceChildren(...data.claims.map((c) => {
    const li = document.createElement("li");
    const label = (c as { label?: string }).label ?? "";
    li.textContent = `${c.id} (${label}): ${c.text}`;
    return li;
  }));
}

function options(sel: HTMLSelectElement, values: string[], label: (v: string) => string): void {
  sel.replaceChildren(...values.map((v) => { const o = document.createElement("option"); o.value = v; o.textContent = label(v); return o; }));
}

function stripRow(name: string, width: number, bits: number, scale: number): HTMLElement {
  const row = document.createElement("div");
  row.className = "strip-row";
  const label = document.createElement("span");
  label.className = "strip-label";
  label.textContent = name;
  const cells = document.createElement("span");
  cells.className = "cells";
  cells.style.setProperty("--n", String(scale));
  for (let i = 0; i < width; i++) {
    const cell = document.createElement("span");
    cell.className = "cell";
    const fill = Math.max(0, Math.min(1, bits - i));
    if (fill > 0) { const f = document.createElement("span"); f.className = "fill"; f.style.width = `${fill * 100}%`; cell.append(f); }
    cells.append(cell);
  }
  const value = document.createElement("span");
  value.className = "strip-value";
  value.textContent = `${fmt(bits)} of ${width} bits`;
  row.append(label, cells, value);
  row.setAttribute("role", "img");
  row.setAttribute("aria-label", `${name}: reads ${fmt(bits)} bits per value out of ${width} stored`);
  return row;
}

function drawStrip(target: HTMLElement, c: Case, title: string): void {
  const scale = Math.max(c.w_int, c.w_dfe, c.w_patch, pinned ? Math.max(pinned.w_int, pinned.w_dfe, pinned.w_patch) : 0);
  const head = document.createElement("p");
  head.className = "strip-title";
  head.textContent = title;
  target.replaceChildren(head, stripRow("INT", c.w_int, c.INT, scale), stripRow("DFE", c.w_dfe, c.DFE, scale), stripRow("PATCH", c.w_patch, c.PATCH, scale));
}

function describe(c: Case): string {
  return `${c.column}, ${MONTH_NAMES[c.month]}, constant ${c.c} (${qLabel(c.q)}), ${c.s}-bit strata`;
}

function evidence(c: Case): void {
  const rows: [string, string][] = [
    ["Rows in the month", c.rows.toLocaleString("en-US")],
    ["Constant c", `${c.c} (${qLabel(c.q)})`],
    ["Stored widths", `INT ${c.w_int}, DFE ${c.w_dfe}, PATCH in-band ${c.w_patch} bits`],
    ["DFE stop length for c", `${c.lt_c} bits`],
    ["Values stored as exceptions", `${c.exceptions.toLocaleString("en-US")} of ${c.rows.toLocaleString("en-US")}`],
    ["Bits read per value", `INT ${fmt(c.INT)}, DFE ${fmt(c.DFE)}, PATCH ${fmt(c.PATCH)}`],
  ];
  $("#evidence").replaceChildren(...rows.flatMap(([k, v]) => { const dt = document.createElement("dt"); dt.textContent = k; const dd = document.createElement("dd"); dd.textContent = v; return [dt, dd]; }));
}

function compare(c: Case): void {
  const box = $("#compare");
  const pinStrip = $("#pinned-strip");
  if (!pinned) { box.hidden = true; pinStrip.hidden = true; return; }
  box.hidden = false;
  pinStrip.hidden = false;
  drawStrip(pinStrip, pinned, `Pinned: ${describe(pinned)}`);
  const t = $<HTMLTableElement>("#compare-table");
  const line = (label: string, a: string, b: string) => `<tr><th scope="row">${label}</th><td>${a}</td><td>${b}</td></tr>`;
  t.innerHTML = `<caption class="sr-only">Pinned and current case side by side</caption><thead><tr><th scope="col">Measure</th><th scope="col">Pinned</th><th scope="col">Current</th></tr></thead><tbody>`
    + line("Case", describe(pinned), describe(c))
    + line("DFE bits per value", fmt(pinned.DFE), fmt(c.DFE))
    + line("PATCH bits per value", fmt(pinned.PATCH), fmt(c.PATCH))
    + line("PATCH over DFE", (pinned.PATCH / pinned.DFE).toFixed(3), (c.PATCH / c.DFE).toFixed(3))
    + "</tbody>";
}

function render(): void {
  const c = find(pick);
  if (!c) return;
  ($("#sel-month") as HTMLSelectElement).value = pick.month;
  ($("#sel-column") as HTMLSelectElement).value = pick.column;
  ($("#sel-q") as HTMLSelectElement).value = pick.q;
  ($("#sel-s") as HTMLSelectElement).value = String(pick.s);
  $("#strip-caption").textContent = `Bit-plane strip for ${describe(c)}. Outlined cells: bits stored per value. Shaded: bits read per value.`;
  drawStrip($("#strip"), c, `Current: ${describe(c)}`);
  const r = c.PATCH / c.DFE;
  $("#ratio").textContent = `PATCH over DFE for this case: ${r.toFixed(3)} (${r < 1 ? "the patched layout reads fewer bits" : "DFE reads fewer bits"}).`;
  evidence(c);
  compare(c);
  $("#pin").textContent = pinned ? "Unpin the pinned case" : "Pin this case for comparison";
  writePrefs(PREFS_KEY, pick);
}

function setup(): void {
  const months = uniq(cases.map((c) => c.month));
  const cols = uniq(cases.map((c) => c.column));
  const qs = uniq(cases.map((c) => c.q));
  options($("#sel-month"), months, (m) => MONTH_NAMES[m] ?? m);
  options($("#sel-column"), cols, (c) => c);
  options($("#sel-q"), qs, qLabel);
  options($("#sel-s"), ["4", "8"], (s) => `${s}-bit`);
  const saved = readPrefs<Pick>(PREFS_KEY, SAVED);
  const candidate = { month: String(saved.month), column: String(saved.column), q: String(saved.q), s: Number(saved.s) };
  pick = find(candidate) ? candidate : { ...SAVED };

  const ex = find(SAVED)!;
  $("#saved-example").textContent = `${describe(ex)}: DFE reads ${fmt(ex.DFE)} bits per value, the patched layout ${fmt(ex.PATCH)}, plain INT ${fmt(ex.INT)}.`;
  const mini = $("#mini-strip");
  drawStrip(mini, ex, "");

  const onChange = () => {
    pick = { month: ($("#sel-month") as HTMLSelectElement).value, column: ($("#sel-column") as HTMLSelectElement).value, q: ($("#sel-q") as HTMLSelectElement).value, s: Number(($("#sel-s") as HTMLSelectElement).value) };
    render();
  };
  ["#sel-month", "#sel-column", "#sel-q", "#sel-s"].forEach((s) => $(s).addEventListener("change", onChange));

  $("#open-inspector").addEventListener("click", () => {
    pick = { ...SAVED };
    const d = $<HTMLDetailsElement>("#d-app");
    d.open = true;
    render();
    $("#sel-month").focus();
  });
  $("#pin").addEventListener("click", () => { pinned = pinned ? null : find(pick) ?? null; render(); });
  $("#export").addEventListener("click", () => {
    const rows = [find(pick)!, ...(pinned ? [pinned] : [])].map((c) => ({ ...c, ratio_patch_over_dfe: c.PATCH / c.DFE }));
    downloadJson(`study-081-case-${pick.column}-${pick.month}-q${pick.q}-s${pick.s}.json`, { cases: rows }, data, ["C1", "C3", "C8"]);
  });

  const playBtn = $("#play");
  const state = $("#playstate");
  if (reducedMotion.matches) { playBtn.hidden = true; $("#pause").hidden = true; state.hidden = true; }
  const playback = new Playback(qs.length, 900, (i) => { pick = { ...pick, q: qs[i] }; render(); }, (s) => { state.textContent = s; });
  playBtn.addEventListener("click", () => { playback.reset(); playback.play(); });
  $("#pause").addEventListener("click", () => playback.pause());
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    data = await loadData();
    const raw = (data as { cases?: unknown }).cases;
    if (!Array.isArray(raw) || raw.length === 0) throw new Error("no cases");
    cases = raw as Case[];
    fillClaims();
    setup();
    render();
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

$("#retry").addEventListener("click", () => void start());
void start();
