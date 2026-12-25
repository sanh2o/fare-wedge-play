(function () {
  "use strict";

  const PALETTE = {
    teal: "#1A6B6D",
    terra: "#C0553A",
    ochre: "#B58129",
    sage: "#4B7957",
    indigo: "#445B7E",
    slate: "#2A343B",
    ink: "#1F272D",
    grid: "#D3CEC2",
  };

  const tooltip = d3.select("#tooltip");
  let BUNDLE = null;
  let GEOJSON = null;

  function showTip(evt, html) {
    tooltip.classed("hidden", false).html(html);
    const x = Math.min(window.innerWidth - 295, evt.clientX + 14);
    const y = Math.min(window.innerHeight - 130, evt.clientY + 14);
    tooltip.style("left", x + "px").style("top", y + "px");
  }
  function hideTip() { tooltip.classed("hidden", true); }

  function setupTabs() {
    const btns = document.querySelectorAll(".tab-btn");
    const panels = document.querySelectorAll(".tab-panel");
    const show = (id) => {
      if (![...btns].some((b) => b.dataset.tab === id)) return;
      btns.forEach((b) => b.classList.toggle("active", b.dataset.tab === id));
      panels.forEach((p) => p.classList.toggle("active", p.id === id));
    };
    btns.forEach((b) => b.addEventListener("click", () => show(b.dataset.tab)));
    // An address such as #tab-map opens that tab.
    const fromAddress = () => show(window.location.hash.slice(1));
    window.addEventListener("hashchange", fromAddress);
    fromAddress();
  }

  function renderBridgeChart(data) {
    const el = d3.select("#chart-bridge").html("");
    const w = 520, h = 290, m = { top: 24, right: 20, bottom: 42, left: 52 };
    const svg = el.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const bu = data.bridge_2019_05_to_2026_05.HV0003;
    const bl = data.bridge_2019_05_to_2026_05.HV0005;
    const rows = [
      { op: "Uber (HV0003)", drv: bu.delta_driver_pay_usd, wdg: bu.delta_platform_wedge_usd, stat: bu.delta_statutory_usd, tot: bu.delta_rider_ex_tip_usd },
      { op: "Lyft (HV0005)", drv: bl.delta_driver_pay_usd, wdg: bl.delta_platform_wedge_usd, stat: bl.delta_statutory_usd, tot: bl.delta_rider_ex_tip_usd },
    ];
    const x = d3.scaleBand().domain(rows.map((r) => r.op)).range([m.left, w - m.right]).padding(0.4);
    const y = d3.scaleLinear().domain([0, 15.5]).range([h - m.bottom, m.top]);

    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`).call(d3.axisBottom(x));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((d) => `+$${d}`));

    const stackKeys = [
      { k: "drv", label: "Driver Pay", color: PALETTE.teal },
      { k: "wdg", label: "Platform Wedge", color: PALETTE.terra },
      { k: "stat", label: "Statutory & Tolls", color: PALETTE.indigo },
    ];
    rows.forEach((r) => {
      let base = 0;
      stackKeys.forEach((sk) => {
        const val = r[sk.k];
        svg.append("rect")
          .attr("x", x(r.op)).attr("width", x.bandwidth())
          .attr("y", y(base + val)).attr("height", Math.max(0, y(base) - y(base + val)))
          .attr("fill", sk.color)
          .on("mousemove", (ev) => showTip(ev, `${r.op}<br>${sk.label}: +$${val.toFixed(2)} (${(100 * val / r.tot).toFixed(1)}%)`))
          .on("mouseleave", hideTip);
        base += val;
      });
      svg.append("text").attr("class", "bar-label")
        .attr("x", x(r.op) + x.bandwidth() / 2).attr("y", y(r.tot) - 6)
        .attr("text-anchor", "middle").text(`+$${r.tot.toFixed(2)}`);
    });

    const leg = svg.append("g").attr("transform", `translate(${m.left}, 8)`);
    stackKeys.forEach((sk, i) => {
      const gx = i * 130;
      leg.append("rect").attr("x", gx).attr("y", 0).attr("width", 10).attr("height", 10).attr("fill", sk.color);
      leg.append("text").attr("x", gx + 14).attr("y", 9).attr("font-size", 10).attr("fill", PALETTE.ink).text(sk.label);
    });
  }

  function renderIqrChart(data) {
    const el = d3.select("#chart-iqr").html("");
    const w = 520, h = 290, m = { top: 24, right: 24, bottom: 42, left: 52 };
    const svg = el.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const u = data.matched_corridor_dispersion.HV0003.series;
    const l = data.matched_corridor_dispersion.HV0005.series;
    const x = d3.scalePoint().domain(u.map((d) => d.ym)).range([m.left, w - m.right]).padding(0.2);
    const y = d3.scaleLinear().domain([0.1, 0.54]).range([h - m.bottom, m.top]);

    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`).call(d3.axisBottom(x));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(y).ticks(5));

    const line = d3.line().x((d) => x(d.ym)).y((d) => y(d.weighted_mean_cell_iqr));
    [
      { rows: u, color: PALETTE.teal, name: "Uber (16,246 cells)" },
      { rows: l, color: PALETTE.terra, name: "Lyft (9,742 cells)" },
    ].forEach((s, idx) => {
      svg.append("path").datum(s.rows).attr("fill", "none").attr("stroke", s.color).attr("stroke-width", 2.2).attr("d", line);
      svg.selectAll(`.dot-${idx}`).data(s.rows).enter().append("circle")
        .attr("cx", (d) => x(d.ym)).attr("cy", (d) => y(d.weighted_mean_cell_iqr)).attr("r", 4).attr("fill", s.color)
        .on("mousemove", (ev, d) => showTip(ev, `${s.name}<br>${d.ym}<br>IQR: ${d.weighted_mean_cell_iqr.toFixed(3)}<br>Neg wedge: ${(d.weighted_share_negative * 100).toFixed(1)}%`))
        .on("mouseleave", hideTip);
      svg.append("text").attr("x", w - m.right - 140).attr("y", 14 + idx * 14).attr("font-size", 10).attr("fill", s.color).text(`● ${s.name}`);
    });
  }

  function renderCbdChart(data) {
    const el = d3.select("#chart-cbd").html("");
    const w = 520, h = 290, m = { top: 24, right: 20, bottom: 48, left: 48 };
    const svg = el.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const rows = data.daily_cbd_transition;
    const x = d3.scalePoint().domain(rows.map((d) => d.date)).range([m.left, w - m.right]);
    const y = d3.scaleLinear().domain([0, 44]).range([h - m.bottom, m.top]);

    const tickDates = rows.filter((d, i) => i % 8 === 0 || d.date === "2025-01-05").map((d) => d.date);
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`)
      .call(d3.axisBottom(x).tickValues(tickDates).tickFormat((s) => s.slice(5)));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((d) => `${d}%`));

    svg.append("line").attr("x1", x("2025-01-05")).attr("x2", x("2025-01-05")).attr("y1", m.top).attr("y2", h - m.bottom)
      .attr("stroke", PALETTE.terra).attr("stroke-dasharray", "4,3").attr("stroke-width", 1.5);
    svg.append("text").attr("x", x("2025-01-05") + 6).attr("y", m.top + 10).attr("font-size", 10).attr("fill", PALETTE.terra).text("Jan 5 launch");

    const line = d3.line().x((d) => x(d.date)).y((d) => y(d.cbd_share_pct));
    svg.append("path").datum(rows).attr("fill", "none").attr("stroke", PALETTE.indigo).attr("stroke-width", 2.2).attr("d", line);
    svg.selectAll(".cbd-dot").data(rows).enter().append("circle")
      .attr("cx", (d) => x(d.date)).attr("cy", (d) => y(d.cbd_share_pct)).attr("r", 2.8).attr("fill", PALETTE.indigo)
      .on("mousemove", (ev, d) => showTip(ev, `${d.date}<br>CBD fee share: ${d.cbd_share_pct.toFixed(1)}%<br>Avg CBD fee: $${d.cbd_fee_avg.toFixed(2)}<br>Avg wedge: $${d.wedge_avg.toFixed(2)}`))
      .on("mouseleave", hideTip);
  }

  function renderRainChart(data) {
    const el = d3.select("#chart-rain").html("");
    const w = 520, h = 290, m = { top: 24, right: 20, bottom: 42, left: 52 };
    const svg = el.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const ru = data.rain_shocks_e4.HV0003_peak1.heavy_vs_dry;
    const rows = [
      { label: "Driver Pay (56.5%)", val: ru.delta_driver_pay_usd, color: PALETTE.sage },
      { label: "Platform Wedge (43.5%)", val: ru.delta_wedge_usd, color: PALETTE.terra },
    ];
    const x = d3.scaleBand().domain(rows.map((r) => r.label)).range([m.left, w - m.right]).padding(0.42);
    const y = d3.scaleLinear().domain([0, 2.4]).range([h - m.bottom, m.top]);
    svg.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`).call(d3.axisBottom(x));
    svg.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(y).ticks(5).tickFormat((d) => `+$${d.toFixed(1)}`));

    rows.forEach((r) => {
      svg.append("rect").attr("x", x(r.label)).attr("width", x.bandwidth()).attr("y", y(r.val)).attr("height", y(0) - y(r.val)).attr("fill", r.color);
      svg.append("text").attr("class", "bar-label").attr("x", x(r.label) + x.bandwidth() / 2).attr("y", y(r.val) - 6).attr("text-anchor", "middle").text(`+$${r.val.toFixed(2)}`);
    });
    svg.append("text").attr("x", m.left).attr("y", 14).attr("font-size", 10).attr("fill", PALETTE.ink)
      .text(`Heavy rain vs dry: Δbase=+$${ru.delta_base_fare_usd.toFixed(2)} | Δwait P50=+${ru.delta_wait_p50_sec.toFixed(1)}s | ΔP90=+${ru.delta_wait_p90_sec.toFixed(1)}s`);
  }

  function renderSecTable(data) {
    const rows = data.sec_10k_summary;
    const html = ["<table><thead><tr><th>Ticker</th><th>FY</th><th class='num'>Revenue ($B)</th><th class='num'>Gross Margin %</th><th class='num'>S&amp;M / Rev %</th><th class='num'>Op. Margin %</th><th class='num'>Net Margin %</th></tr></thead><tbody>"];
    rows.forEach((r) => {
      html.push(`<tr><td class="mono">${r.ticker}</td><td class="mono">${r.fiscal_year}</td><td class="num">$${(r.revenue_usd / 1e9).toFixed(2)}B</td><td class="num">${r.gross_margin_pct.toFixed(1)}%</td><td class="num">${r.sm_intensity_pct.toFixed(1)}%</td><td class="num">${r.operating_margin_pct.toFixed(1)}%</td><td class="num">${r.net_margin_pct.toFixed(1)}%</td></tr>`);
    });
    html.push("</tbody></table>");
    document.getElementById("sec-table-wrap").innerHTML = html.join("");
  }

  function renderMap(data, geojson) {
    const metricSel = document.getElementById("map-metric");
    const metric = metricSel.value;
    const byId = new Map(data.zones_263.map((z) => [z.id, z]));
    const svg = d3.select("#nyc-map").html("");
    const proj = d3.geoMercator().fitExtent([[18, 18], [682, 502]], geojson);
    const path = d3.geoPath(proj);

    const cfg = {
      in_out_ratio: { label: "Dropoffs / Pickups (higher = return deadhead)", domain: [0.6, 2.2], colors: ["#1A6B6D", "#E6E2D9", "#C0553A"] },
      cbd_fee_share_pct: { label: "Jan-2025 Trips with CBD Fee > $0 (%)", domain: [0, 50, 100], colors: ["#E6E2D9", "#8FA2BC", "#445B7E"] },
      wait_save_pct: { label: "M2 → M6 Pickup Wait Savings (%)", domain: [0, 45, 70], colors: ["#E6E2D9", "#98B89F", "#4B7957"] },
      driver_hr_m2: { label: "M2 Outbound Driver $/Active-Hr", domain: [20, 32, 46], colors: ["#F2DDD6", "#B58129", "#1A6B6D"] },
    }[metric];

    const color = d3.scaleLinear().domain(cfg.domain.length === 2 ? [cfg.domain[0], 1.1, cfg.domain[1]] : cfg.domain).range(cfg.colors).clamp(true);
    document.getElementById("map-legend-text").textContent = cfg.label;

    svg.selectAll(".zone-path").data(geojson.features).enter().append("path")
      .attr("class", "zone-path")
      .attr("d", path)
      .attr("fill", (f) => {
        const z = byId.get(f.properties.location_id);
        return z ? color(z[metric]) : "#CCC";
      })
      .on("mousemove", (ev, f) => {
        const z = byId.get(f.properties.location_id);
        if (!z) return;
        showTip(ev, `<strong>#${z.id} ${z.zone}</strong><br>${z.borough}<br>In/Out: ${z.in_out_ratio.toFixed(2)} | CBD: ${z.cbd_fee_share_pct}%<br>Wait M2→M6: ${z.wait_m2_min}→${z.wait_m6_min}m (-${z.wait_save_pct}%)<br>Driver $/hr M2→M6: $${z.driver_hr_m2}→$${z.driver_hr_m6}`);
      })
      .on("mouseleave", hideTip)
      .on("click", (ev, f) => {
        const z = byId.get(f.properties.location_id);
        if (!z) return;
        document.getElementById("zone-inspector").innerHTML = `
          <h3>#${z.id} ${z.zone}</h3>
          <p class="kpi-label">${z.borough}</p>
          <table>
            <tr><td>E4 Peak Pickups</td><td class="num">${z.out_trips.toLocaleString()}</td></tr>
            <tr><td>E4 Peak Dropoffs</td><td class="num">${z.in_trips.toLocaleString()}</td></tr>
            <tr><td>Dropoff / Pickup Ratio</td><td class="num">${z.in_out_ratio.toFixed(3)}</td></tr>
            <tr><td>2025-01 CBD Fee Share</td><td class="num">${z.cbd_fee_share_pct.toFixed(1)}%</td></tr>
            <tr><td>Wait P50 (M2 → M6)</td><td class="num">${z.wait_m2_min} → ${z.wait_m6_min}m</td></tr>
            <tr><td>Wait Savings</td><td class="num">-${z.wait_save_pct}%</td></tr>
            <tr><td>Driver $/hr (M2 → M6)</td><td class="num">$${z.driver_hr_m2} → $${z.driver_hr_m6}</td></tr>
          </table>`;
      });
  }

  function renderEquilibria(data) {
    const v = data.verdicts;
    const cards = [
      { id: "H1", title: "H1 · Cherry-Picking Latency", badge: v.H1.verdict, desc: `Wait P50 ${v.H1.pickup_wait_p50_change_pct}% (req ≥ +10%), Outer P90 ${v.H1.outer_wait_p90_change_pct}% (req ≥ +15%). Peak pay sits above $24/hr floor.` },
      { id: "H2", title: "H2 · Cap & Continuation Bonus", badge: v.H2.verdict, desc: `H2a PASS: Take-rate IQR −${v.H2.H2a_take_rate_iqr_cut_pct.toFixed(1)}%. H2b FAIL: Outer wait −${v.H2.H2b_outer_wait_p50_cut_pct.toFixed(1)}% (req ≥ 8%). H2c FAIL: Outer P75 $${v.H2.H2c_outer_driver_hr_p75.toFixed(2)} < MH P25 $${v.H2.H2c_manhattan_driver_hr_p25.toFixed(2)}.` },
      { id: "H3", title: "H3 · 60s Batch & Flat-Fee Utility", badge: v.H3.verdict, desc: `H3a PASS (64/64 Sobol): Deadhead −${v.H3.H3a_deadhead_hr_cut_pct.toFixed(1)}%, Wait −${v.H3.H3a_wait_p50_cut_pct.toFixed(1)}%. H3b FAIL: Fare −${v.H3.H3b_rider_fare_cut_pct.toFixed(1)}% (req ≥ 8%), Driver +${v.H3.H3b_driver_hr_p50_lift_pct.toFixed(1)}%, Sobol ${v.H3.H3c_sobol_h3b_passes}/64.` },
    ];
    document.getElementById("verdict-cards").innerHTML = cards.map((c) => `
      <div class="card card-accent-terra">
        <p><span class="badge badge-fail">${c.badge}</span></p>
        <h3>${c.title}</h3>
        <p class="kpi-note">${c.desc}</p>
      </div>`).join("");

    const cm = data.equilibria_central;
    const keys = Object.keys(cm);
    const shortLabels = {
      M1_ratecard_2019: "M1 Rate",
      M2_upfront_wedge_current: "M2 Upfr",
      M3_capped_transparent_split: "M3 Cap",
      M4_deadhead_continuation_bonus: "M4 Cont",
      M5_spatial_batch_60s: "M5 60s",
      M6_open_utility_flat_fee: "M6 Util",
    };

    // Wait chart
    const elW = d3.select("#chart-eq-wait").html("");
    const w = 520, h = 290, m = { top: 24, right: 20, bottom: 42, left: 48 };
    const svgW = elW.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const xW = d3.scaleBand().domain(keys.map((k) => shortLabels[k])).range([m.left, w - m.right]).padding(0.28);
    const yW = d3.scaleLinear().domain([0, 17.5]).range([h - m.bottom, m.top]);
    svgW.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`).call(d3.axisBottom(xW));
    svgW.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(yW).ticks(5));
    keys.forEach((k) => {
      const d = cm[k];
      const lbl = shortLabels[k];
      svgW.append("rect").attr("x", xW(lbl)).attr("width", xW.bandwidth() / 2 - 2)
        .attr("y", yW(d.pickup_wait_p50_min)).attr("height", yW(0) - yW(d.pickup_wait_p50_min)).attr("fill", PALETTE.teal)
        .on("mousemove", (ev) => showTip(ev, `${k}<br>Wait P50: ${d.pickup_wait_p50_min.toFixed(2)}m`)).on("mouseleave", hideTip);
      svgW.append("rect").attr("x", xW(lbl) + xW.bandwidth() / 2 + 2).attr("width", xW.bandwidth() / 2 - 2)
        .attr("y", yW(d.outer_wait_p90_min)).attr("height", yW(0) - yW(d.outer_wait_p90_min)).attr("fill", PALETTE.ochre)
        .on("mousemove", (ev) => showTip(ev, `${k}<br>Outer P90: ${d.outer_wait_p90_min.toFixed(2)}m`)).on("mouseleave", hideTip);
    });

    // Driver $/hr whisker chart
    const elD = d3.select("#chart-eq-drv").html("");
    const svgD = elD.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const yD = d3.scaleLinear().domain([16, 56]).range([h - m.bottom, m.top]);
    svgD.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`).call(d3.axisBottom(xW));
    svgD.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(yD).ticks(5).tickFormat((d) => `$${d}`));
    keys.forEach((k) => {
      const d = cm[k];
      const cx = xW(shortLabels[k]) + xW.bandwidth() / 2;
      const col = (k === "M5_spatial_batch_60s" || k === "M6_open_utility_flat_fee") ? PALETTE.sage : PALETTE.indigo;
      svgD.append("line").attr("x1", cx).attr("x2", cx).attr("y1", yD(d.driver_hr_p10)).attr("y2", yD(d.driver_hr_p90)).attr("stroke", col).attr("stroke-width", 2);
      svgD.append("line").attr("x1", cx).attr("x2", cx).attr("y1", yD(d.driver_hr_p25)).attr("y2", yD(d.driver_hr_p75)).attr("stroke", col).attr("stroke-width", 7).attr("opacity", 0.7);
      svgD.append("circle").attr("cx", cx).attr("cy", yD(d.driver_hr_p50)).attr("r", 4.5).attr("fill", PALETTE.slate)
        .on("mousemove", (ev) => showTip(ev, `${k}<br>P10/P50/P90: $${d.driver_hr_p10.toFixed(1)} / $${d.driver_hr_p50.toFixed(1)} / $${d.driver_hr_p90.toFixed(1)}`)).on("mouseleave", hideTip);
    });

    const th = ["<table><thead><tr><th>Mechanism</th><th class='num'>Served/hr</th><th class='num'>Rider Ex-Tip</th><th class='num'>Driver $/hr P50</th><th class='num'>Take IQR</th><th class='num'>Wait P50 (m)</th><th class='num'>Deadhead hr</th><th class='num'>3-Solver Spread</th></tr></thead><tbody>"];
    keys.forEach((k) => {
      const d = cm[k];
      const sp = (data.cross_solver_spreads[k] * 100).toFixed(3);
      th.push(`<tr><td class="mono">${k}</td><td class="num">${Math.round(d.served_trips_hr).toLocaleString()}</td><td class="num">$${d.rider_ex_tip_mean.toFixed(2)}</td><td class="num">$${d.driver_hr_p50.toFixed(2)}</td><td class="num">${d.take_rate_iqr.toFixed(3)}</td><td class="num">${d.pickup_wait_p50_min.toFixed(2)}</td><td class="num">${Math.round(d.pickup_deadhead_hr).toLocaleString()}</td><td class="num">${sp}%</td></tr>`);
    });
    th.push("</tbody></table>");
    document.getElementById("eq-table-wrap").innerHTML = th.join("");
  }

  function renderExploratory(data) {
    const p = data.exploratory_pareto;
    const markups = [...new Set(p.pareto_frontier.map((r) => r.fare_markup))].sort((a, b) => a - b);
    const slider = document.getElementById("markup-slider");
    const cwSel = document.getElementById("cw-select");
    slider.max = String(markups.length - 1);

    function updateSelection() {
      const mk = markups[Number(slider.value)];
      const cw = Number(cwSel.value);
      document.getElementById("markup-readout").textContent = mk.toFixed(2);
      const row = p.pareto_frontier.find((r) => r.fare_markup === mk && Math.abs(r.continuation_transfer_weight - cw) < 1e-6);
      if (!row) return;
      document.getElementById("exp-kpis").innerHTML = `
        <div class="card card-accent-teal"><p class="kpi-label">Rider Ex-Tip Fare</p><p class="kpi-val">$${row.rider_ex_tip_mean.toFixed(2)}</p><p class="kpi-note">-${row.rider_fare_cut_pct.toFixed(1)}% vs M2 (fixed statutory $${row.statutory_mean.toFixed(2)})</p></div>
        <div class="card card-accent-sage"><p class="kpi-label">Driver $/Active-Hr P50</p><p class="kpi-val">$${row.driver_hr_p50.toFixed(2)}</p><p class="kpi-note">+${row.driver_hr_p50_lift_pct.toFixed(1)}% vs M2 ($31.66)</p></div>
        <div class="card card-accent-indigo"><p class="kpi-label">Served Trips vs M2</p><p class="kpi-val">${row.served_trips_pct_m2.toFixed(1)}%</p><p class="kpi-note">Wait P50 ${row.pickup_wait_p50_min.toFixed(2)} min</p></div>
        <div class="card card-accent-terra"><p class="kpi-label">H3b-Style Joint Pass?</p><p class="kpi-val">${row.joint_h3b_style_pass ? "YES" : "NO"}</p><p class="kpi-note">EXPLORATORY (Post-PREREG_V1)</p></div>`;
    }
    slider.addEventListener("input", updateSelection);
    cwSel.addEventListener("change", updateSelection);
    const swIdx = Math.max(0, markups.indexOf(p.sweet_spot.fare_markup));
    slider.value = String(swIdx);
    cwSel.value = p.sweet_spot.continuation_transfer_weight.toFixed(2);
    updateSelection();

    // Pareto scatter
    const elP = d3.select("#chart-pareto").html("");
    const w = 520, h = 290, m = { top: 24, right: 20, bottom: 42, left: 52 };
    const svgP = elP.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const xP = d3.scaleLinear().domain([4, 21]).range([m.left, w - m.right]);
    const yP = d3.scaleLinear().domain([4, 34]).range([h - m.bottom, m.top]);
    svgP.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`).call(d3.axisBottom(xP).tickFormat((d) => `-${d}%`));
    svgP.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(yP).tickFormat((d) => `+${d}%`));
    svgP.append("line").attr("x1", xP(8)).attr("x2", xP(8)).attr("y1", m.top).attr("y2", h - m.bottom).attr("stroke", PALETTE.terra).attr("stroke-dasharray", "4,3");
    svgP.append("line").attr("x1", m.left).attr("x2", w - m.right).attr("y1", yP(12)).attr("y2", yP(12)).attr("stroke", PALETTE.ochre).attr("stroke-dasharray", "3,3");
    svgP.selectAll(".pt").data(p.pareto_frontier).enter().append("circle")
      .attr("cx", (d) => xP(d.rider_fare_cut_pct)).attr("cy", (d) => yP(d.driver_hr_p50_lift_pct))
      .attr("r", (d) => d.label === p.sweet_spot.label ? 7 : 4.5)
      .attr("fill", (d) => d.joint_h3b_style_pass ? PALETTE.sage : PALETTE.indigo)
      .attr("stroke", PALETTE.slate).attr("stroke-width", (d) => d.label === p.sweet_spot.label ? 1.8 : 0.6)
      .on("mousemove", (ev, d) => showTip(ev, `${d.label}<br>Fare cut: -${d.rider_fare_cut_pct.toFixed(1)}%<br>Driver lift: +${d.driver_hr_p50_lift_pct.toFixed(1)}%<br>Trips: ${d.served_trips_pct_m2.toFixed(1)}%`)).on("mouseleave", hideTip);

    // H1 diagnostic
    const diag = p.h1_reservation_wage_diagnostic;
    const elH = d3.select("#chart-h1diag").html("");
    const svgH = elH.append("svg").attr("viewBox", `0 0 ${w} ${h}`);
    const xH = d3.scalePoint().domain(diag.map((d) => `$${d.reservation_usd_hr}`)).range([m.left, w - m.right]).padding(0.2);
    const minY = Math.min(-30, d3.min(diag, (d) => Math.min(d.delta_wait_p50_pct, d.delta_outer_p90_pct)) - 4);
    const maxY = Math.max(18, d3.max(diag, (d) => Math.max(d.delta_wait_p50_pct, d.delta_outer_p90_pct)) + 4);
    const yH = d3.scaleLinear().domain([minY, maxY]).range([h - m.bottom, m.top]);
    svgH.append("g").attr("class", "axis").attr("transform", `translate(0,${h - m.bottom})`).call(d3.axisBottom(xH));
    svgH.append("g").attr("class", "axis").attr("transform", `translate(${m.left},0)`).call(d3.axisLeft(yH).tickFormat((d) => `${d}%`));
    svgH.append("line").attr("x1", m.left).attr("x2", w - m.right).attr("y1", yH(0)).attr("y2", yH(0)).attr("stroke", PALETTE.slate).attr("stroke-dasharray", "3,3");
    const ln1 = d3.line().x((d) => xH(`$${d.reservation_usd_hr}`)).y((d) => yH(d.delta_wait_p50_pct));
    const ln2 = d3.line().x((d) => xH(`$${d.reservation_usd_hr}`)).y((d) => yH(d.delta_outer_p90_pct));
    svgH.append("path").datum(diag).attr("fill", "none").attr("stroke", PALETTE.terra).attr("stroke-width", 2.2).attr("d", ln1);
    svgH.append("path").datum(diag).attr("fill", "none").attr("stroke", PALETTE.ochre).attr("stroke-width", 2.0).attr("stroke-dasharray", "5,3").attr("d", ln2);
    svgH.selectAll(".dh1").data(diag).enter().append("circle")
      .attr("cx", (d) => xH(`$${d.reservation_usd_hr}`)).attr("cy", (d) => yH(d.delta_wait_p50_pct)).attr("r", 4).attr("fill", PALETTE.terra)
      .on("mousemove", (ev, d) => showTip(ev, `Res. wage $${d.reservation_usd_hr}/hr<br>ΔWait P50: ${d.delta_wait_p50_pct.toFixed(1)}%<br>ΔOuter P90: ${d.delta_outer_p90_pct.toFixed(1)}%`)).on("mouseleave", hideTip);
  }

  async function init() {
    setupTabs();
    const [bRes, gRes] = await Promise.all([fetch("data/observatory_bundle.json"), fetch("data/zones_263.geojson")]);
    BUNDLE = await bRes.json();
    GEOJSON = await gRes.json();
    document.getElementById("paper-sha").textContent = `PREREG_V1 SHA-256: ${BUNDLE.prereg_v1_sha256}`;
    renderBridgeChart(BUNDLE);
    renderIqrChart(BUNDLE);
    renderCbdChart(BUNDLE);
    renderRainChart(BUNDLE);
    renderSecTable(BUNDLE);
    renderMap(BUNDLE, GEOJSON);
    document.getElementById("map-metric").addEventListener("change", () => renderMap(BUNDLE, GEOJSON));
    renderEquilibria(BUNDLE);
    renderExploratory(BUNDLE);
  }

  init().catch((err) => {
    console.error("FareWedgePlay init error:", err);
  });
})();
