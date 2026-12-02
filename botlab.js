"use strict";
(function () {
  const COLORS = ["#1f7a8c", "#c58a2b", "#1f9d68", "#7b5ea7", "#d64b4b", "#2f3847", "#9aa39b"];
  const REASONS = { tp: "TP", sl: "SL", time: "14 días", flip: "Giro de tendencia", stop_moved: "Stop movido" };
  const $ = (id) => document.getElementById(id);
  const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(v)) ? "–"
    : Number(v).toLocaleString("es-ES", { minimumFractionDigits: d, maximumFractionDigits: d });
  const signed = (v, d = 2, suffix = "") => (v === null || v === undefined) ? "–"
    : `<span class="${v > 0 ? "bl-pos" : v < 0 ? "bl-neg" : ""}">${v > 0 ? "+" : ""}${fmt(v, d)}${suffix}</span>`;
  const date = (iso) => iso ? new Date(iso).toLocaleString("es-ES", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "UTC" }) + " UTC" : "–";
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const EXP_LABEL = { dentro: "Dentro de lo esperado", por_debajo: "Por debajo de lo esperado", por_encima: "Por encima de lo esperado",
    demasiado_pronto: "Demasiado pronto", sin_referencia: "Sin referencia" };
  const expTag = (e) => e ? `<span class="bl-exp bl-exp-${esc(e.status)}" title="${esc(expTitle(e))}">${esc(EXP_LABEL[e.status] || e.status)}</span>` : "–";
  function expTitle(e) {
    if (!e) return "";
    if (e.status === "demasiado_pronto") return `Faltan datos: la primera comparación es a los ${e.min_days} días.`;
    if (e.status === "sin_referencia") return "Este bot no tiene bandas históricas.";
    return `Plazo ${e.horizon_days} días · rentabilidad habitual ${fmt(e.return_p5, 1)} % a ${fmt(e.return_p95, 1)} % (mediana ${fmt(e.return_p50, 1)} %) · caída habitual hasta ${fmt(e.drawdown_p95, 1)} %`;
  }
  let state = { bots: [], selected: null };

  async function getJSON(url) {
    const res = await fetch(url, { credentials: "same-origin", cache: "no-store" });
    if (res.status === 401) throw new Error("auth");
    if (!res.ok) throw new Error(`http_${res.status}`);
    return res.json();
  }

  function renderStatus(data) {
    if (!data.available) { $("blStatus").textContent = "El laboratorio todavía no está activado en el servidor."; return; }
    const ok = data.last_ok || {};
    const run = data.last_run || {};
    const warn = run.status && run.status !== "ok" ? ` · <strong class="bl-neg">última ejecución: ${esc(run.status)}</strong>` : "";
    $("blStatus").innerHTML = ok.finished_at
      ? `Actualizado: <strong>${date(ok.finished_at)}</strong> · datos hasta ${date(ok.last_candle_at)} · se recalcula cada 4 horas${warn}`
      : `Aún no hay ejecuciones completadas${warn}`;
  }

  function renderTable() {
    const rows = state.bots.map((b, k) => {
      const color = COLORS[k % COLORS.length];
      const ref = b.status === "reference";
      const sel = state.selected === b.id ? " bl-selected" : "";
      return `<tr class="${ref ? "" : "bl-row"}${sel}" data-id="${esc(b.id)}">
        <td><span class="bl-dot" style="background:${color}"></span>${esc(b.name)}<span class="bl-tag">${esc(b.validation || "")}</span></td>
        <td>${esc(b.risk_label || "–")}</td>
        <td>${fmt(b.equity)}</td>
        <td>${signed(b.return_pct, 2, " %")}</td>
        <td>${ref ? "–" : fmt(b.max_drawdown, 1) + " %"}</td>
        <td style="text-align:left">${ref ? "–" : expTag(b.expected)}</td>
        <td>${ref ? "–" : b.closed_trades}</td>
        <td>${b.win_rate === null || ref ? "–" : fmt(b.win_rate, 0) + " %"}</td>
        <td>${ref ? "–" : fmt(b.fees)}</td>
        <td>${ref ? "–" : signed(b.funding)}</td>
        <td>${ref ? "–" : `${b.open_positions} (${b.open_long}/${b.open_positions - b.open_long})`}</td>
      </tr>`;
    });
    $("blRows").innerHTML = rows.join("") || `<tr><td colspan="11" class="bl-empty">Sin bots todavía.</td></tr>`;
    document.querySelectorAll("#blRows tr.bl-row").forEach((tr) => tr.addEventListener("click", () => selectBot(tr.dataset.id)));
  }

  function renderChart() {
    const series = state.bots.map((b, k) => ({ name: b.name, color: COLORS[k % COLORS.length], pts: b.curve || [] })).filter((s) => s.pts.length);
    if (!series.length) { $("blChart").innerHTML = `<p class="bl-empty">Todavía no hay datos. Los bots empiezan a las 00:00 UTC siguientes a su activación.</p>`; $("blLegend").innerHTML = ""; return; }
    const days = [...new Set(series.flatMap((s) => s.pts.map((p) => p.day)))].sort();
    const vals = series.flatMap((s) => s.pts.map((p) => p.equity));
    let lo = Math.min(...vals, 1000), hi = Math.max(...vals, 1000);
    const pad = (hi - lo) * 0.08 || 10; lo -= pad; hi += pad;
    const W = 1000, H = 300, L = 56, R = 12, T = 12, B = 28;
    const x = (d) => L + (days.length === 1 ? (W - L - R) / 2 : (days.indexOf(d) / (days.length - 1)) * (W - L - R));
    const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
    const ticks = 4, grid = [];
    for (let i = 0; i <= ticks; i++) {
      const v = lo + (hi - lo) * i / ticks;
      grid.push(`<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end" font-size="11" fill="var(--muted)">${fmt(v, 0)}</text>`);
    }
    grid.push(`<line x1="${L}" x2="${W - R}" y1="${y(1000)}" y2="${y(1000)}" stroke="var(--muted)" stroke-dasharray="4 4"/>`);
    const labels = [days[0], days[days.length - 1]].filter((d, i, a) => a.indexOf(d) === i)
      .map((d) => `<text x="${x(d)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="var(--muted)">${d.slice(8, 10)}/${d.slice(5, 7)}</text>`);
    const lines = series.map((s) => {
      const pts = s.pts.map((p) => `${x(p.day).toFixed(1)},${y(p.equity).toFixed(1)}`).join(" ");
      return s.pts.length > 1 ? `<polyline fill="none" stroke="${s.color}" stroke-width="2" points="${pts}"/>`
        : `<circle cx="${x(s.pts[0].day)}" cy="${y(s.pts[0].equity)}" r="3" fill="${s.color}"/>`;
    });
    $("blChart").innerHTML = `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="Capital de cada bot">${grid.join("")}${labels.join("")}${lines.join("")}</svg>`;
    $("blLegend").innerHTML = series.map((s) => `<span><span class="bl-dot" style="background:${s.color}"></span>${esc(s.name)}</span>`).join("");
  }

  async function selectBot(id) {
    state.selected = id; renderTable();
    const data = await getJSON(`/api/botlab/bots/${encodeURIComponent(id)}`);
    const b = data.bot, ov = state.bots.find((x) => x.id === id) || {};
    $("blDetail").hidden = false;
    $("blDetailTitle").textContent = b.name;
    $("blDetailDesc").textContent = `${b.description || ""} Inicio: ${date(b.start_at)}.`;
    $("blKpis").innerHTML = [
      ["Capital", fmt(ov.equity)], ["Rentabilidad", signed(ov.return_pct, 2, " %")], ["Caída máxima", fmt(ov.max_drawdown, 1) + " %"],
      ["Neto cerrado", signed(ov.net_closed)], ["No realizado", signed(ov.unrealised)], ["% ganadoras", ov.win_rate === null ? "–" : fmt(ov.win_rate, 0) + " %"],
    ].map(([k, v]) => `<div class="bl-kpi"><span>${k}</span><strong>${v}</strong></div>`).join("")
      + (ov.expected ? `<div class="bl-kpi" style="grid-column: 1 / -1"><span>Frente a lo esperado</span><strong style="font-size:15px">${expTag(ov.expected)}</strong><div class="bl-note" style="margin-top:6px">${esc(expTitle(ov.expected))}</div></div>` : "");
    $("blOpen").innerHTML = data.open.map((p) => `<tr>
      <td>${esc(p.symbol.replace("USDT", ""))}</td><td>${p.side === "long" ? "LONG" : "SHORT"}</td><td>${date(p.entry_at)}</td>
      <td>${fmt(p.entry_price, 4)}</td><td>${fmt(p.sl_price, 4)}</td><td>${fmt(p.tp_price, 4)}</td><td>${fmt(p.notional)}</td>
      <td>${fmt(p.mark_price, 4)}</td><td>${signed(p.unrealised)}</td></tr>`).join("") || `<tr><td colspan="9" class="bl-empty">Sin posiciones abiertas.</td></tr>`;
    $("blClosed").innerHTML = data.closed.map((p) => `<tr>
      <td>${esc(p.symbol.replace("USDT", ""))}</td><td>${p.side === "long" ? "LONG" : "SHORT"}</td><td>${date(p.entry_at)}</td><td>${date(p.exit_at)}</td>
      <td>${esc(REASONS[p.reason] || p.reason)}</td><td>${fmt(p.entry_price, 4)}</td><td>${fmt(p.exit_price, 4)}</td>
      <td>${fmt(p.fees)}</td><td>${signed(p.funding)}</td><td>${signed(p.net_pnl)}</td></tr>`).join("") || `<tr><td colspan="10" class="bl-empty">Todavía sin operaciones cerradas.</td></tr>`;
  }

  async function load() {
    try {
      const data = await getJSON("/api/botlab/overview");
      renderStatus(data);
      state.bots = data.bots || [];
      renderTable(); renderChart();
      if (state.selected) await selectBot(state.selected);
    } catch (err) {
      $("blStatus").innerHTML = err.message === "auth"
        ? `Inicia sesión en <a href="/">el simulador</a> para ver el laboratorio.`
        : "No se ha podido cargar el laboratorio. Vuelve a intentarlo en unos minutos.";
    }
  }
  load();
  setInterval(load, 5 * 60 * 1000);
})();
