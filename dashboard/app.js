(function () {
  "use strict";

  const DATA = window.HR_ATTRITION_DATA;
  if (!DATA || !Array.isArray(DATA.employees)) {
    document.body.innerHTML =
      '<div style="padding:32px;font-family:sans-serif;"><h2>Dashboard data not loaded</h2><p>Run <code>python scripts/run_pipeline.py</code> first to generate <code>dashboard/data.js</code>.</p></div>';
    return;
  }

  const COLORS = {
    navy: "#1E3A5F",
    crimson: "#DC2626",
    amber: "#D97706",
    teal: "#0D9488",
    blue: "#2563EB",
    slate: "#64748B",
    grid: "#E2E8F0",
  };

  const state = {
    activePage: "page-1",
    dept: "ALL",
    role: "ALL",
    overtime: "ALL",
    quartile: "ALL",
    risk: "ALL",
    status: "ALL",
    search: "",
  };

  const els = {
    dept: document.getElementById("slicer-dept"),
    role: document.getElementById("slicer-role"),
    overtime: document.getElementById("slicer-overtime"),
    quartile: document.getElementById("slicer-quartile"),
    risk: document.getElementById("slicer-risk"),
    status: document.getElementById("slicer-status"),
    search: document.getElementById("watchlist-search"),
    resetBtn: document.getElementById("reset-filters-btn"),
    pill: document.getElementById("filtered-count-pill"),
    simOtEff: document.getElementById("sim-ot-eff"),
    simPayLift: document.getElementById("sim-pay-lift"),
    simRepMult: document.getElementById("sim-rep-mult"),
  };

  function populateSlicerOptions() {
    const depts = [...new Set(DATA.employees.map((e) => e.Department))].sort();
    depts.forEach((d) => {
      const opt = document.createElement("option");
      opt.value = d;
      opt.textContent = d;
      els.dept.appendChild(opt);
    });

    const roles = [...new Set(DATA.employees.map((e) => e.JobRole))].sort();
    roles.forEach((r) => {
      const opt = document.createElement("option");
      opt.value = r;
      opt.textContent = r;
      els.role.appendChild(opt);
    });
  }

  function getFilteredEmployees() {
    return DATA.employees.filter((e) => {
      if (state.dept !== "ALL" && e.Department !== state.dept) return false;
      if (state.role !== "ALL" && e.JobRole !== state.role) return false;
      if (state.overtime !== "ALL" && e.OverTime !== state.overtime) return false;
      if (state.quartile !== "ALL" && e.IncomeQuartile !== state.quartile) return false;
      if (state.risk !== "ALL" && e.RiskTier !== state.risk) return false;
      if (state.status !== "ALL" && e.Attrition !== state.status) return false;
      return true;
    });
  }

  function fmtPct(num) {
    return `${Number(num).toFixed(1)}%`;
  }

  function fmtMoney(num) {
    return `$${Math.round(num).toLocaleString("en-US")}`;
  }

  function groupStats(rows, keyFn, orderedKeys = null) {
    const map = new Map();
    rows.forEach((r) => {
      const key = keyFn(r);
      if (!map.has(key)) {
        map.set(key, { key, total: 0, leavers: 0, otCount: 0, incomeSum: 0 });
      }
      const g = map.get(key);
      g.total += 1;
      g.leavers += r.AttritionFlag;
      g.otCount += r.OverTimeFlag;
      g.incomeSum += r.MonthlyIncome;
    });

    let items = Array.from(map.values()).map((g) => ({
      ...g,
      rate: g.total ? (g.leavers / g.total) * 100 : 0,
      otShare: g.total ? (g.otCount / g.total) * 100 : 0,
      avgIncome: g.total ? g.incomeSum / g.total : 0,
    }));

    if (orderedKeys) {
      const rank = new Map(orderedKeys.map((k, i) => [k, i]));
      items.sort((a, b) => (rank.get(a.key) ?? 999) - (rank.get(b.key) ?? 999));
    }
    return items;
  }

  function heatColor(rate) {
    if (rate >= 45) return { bg: "#991b1b", fg: "#ffffff" };
    if (rate >= 30) return { bg: "#dc2626", fg: "#ffffff" };
    if (rate >= 20) return { bg: "#f59e0b", fg: "#0f172a" };
    if (rate >= 12) return { bg: "#fde68a", fg: "#0f172a" };
    return { bg: "#dcfce7", fg: "#065f46" };
  }

  function renderKpis(containerId, cards) {
    const el = document.getElementById(containerId);
    el.innerHTML = cards
      .map(
        (c) => `
      <div class="kpi-card ${c.tone || ""}">
        <div class="kpi-label">${c.label}</div>
        <div class="kpi-value">${c.value}</div>
        <div class="kpi-sub">${c.sub}</div>
      </div>`
      )
      .join("");
  }

  function renderHorizontalBars(containerId, items, options = {}) {
    const el = document.getElementById(containerId);
    if (!items.length) {
      el.innerHTML = '<p class="card-hint">No matching records for current slicers.</p>';
      return;
    }

    const width = 560;
    const rowH = options.rowH || 34;
    const labelW = options.labelW || 175;
    const rightPad = 95;
    const height = items.length * rowH + 34;
    const maxVal = Math.max(options.minMax || 45, ...items.map((d) => d.rate)) * 1.15;
    const barWMax = width - labelW - rightPad;

    const rowsSvg = items
      .map((item, i) => {
        const y = 16 + i * rowH;
        const w = Math.max(2, (item.rate / maxVal) * barWMax);
        const fill =
          options.colorFn
            ? options.colorFn(item)
            : item.rate >= 23
            ? COLORS.crimson
            : item.rate >= 15
            ? COLORS.amber
            : COLORS.navy;
        const clickAttr = options.onClickAttr ? `data-filter="${encodeURIComponent(item.key)}"` : "";
        const cls = options.onClickAttr ? "clickable-bar" : "";
        return `
          <g class="${cls}" ${clickAttr}>
            <text x="${labelW - 10}" y="${y + 15}" text-anchor="end" font-size="12" fill="#1E293B" font-weight="600">${item.key}</text>
            <rect x="${labelW}" y="${y + 2}" width="${w}" height="20" rx="4" fill="${fill}" />
            <text x="${labelW + w + 8}" y="${y + 16}" font-size="11.5" font-weight="700" fill="#0F172A">${fmtPct(item.rate)} (${item.leavers}/${item.total})</text>
          </g>`;
      })
      .join("");

    el.innerHTML = `<svg viewBox="0 0 ${width} ${height}">${rowsSvg}</svg>`;

    if (options.onClick) {
      el.querySelectorAll(".clickable-bar").forEach((g) => {
        g.addEventListener("click", () => options.onClick(decodeURIComponent(g.dataset.filter)));
      });
    }
  }

  function renderVerticalBars(containerId, items, options = {}) {
    const el = document.getElementById(containerId);
    if (!items.length) {
      el.innerHTML = '<p class="card-hint">No matching records for current slicers.</p>';
      return;
    }

    const width = 540;
    const height = 240;
    const padL = 42;
    const padR = 16;
    const padT = 26;
    const padB = 42;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;
    const maxVal = Math.max(options.minMax || 35, ...items.map((d) => d.rate)) * 1.18;
    const slotW = plotW / items.length;
    const barW = Math.min(54, slotW * 0.56);

    const gridLines = [0, 10, 20, 30, 40]
      .filter((v) => v <= maxVal)
      .map((v) => {
        const y = padT + plotH - (v / maxVal) * plotH;
        return `
          <line x1="${padL}" y1="${y}" x2="${width - padR}" y2="${y}" stroke="${COLORS.grid}" stroke-width="1" />
          <text x="${padL - 6}" y="${y + 4}" text-anchor="end" font-size="10.5" fill="${COLORS.slate}">${v}%</text>`;
      })
      .join("");

    const barsSvg = items
      .map((item, i) => {
        const h = (item.rate / maxVal) * plotH;
        const x = padL + i * slotW + (slotW - barW) / 2;
        const y = padT + plotH - h;
        const fill =
          options.colorFn
            ? options.colorFn(item)
            : item.rate >= 25
            ? COLORS.crimson
            : item.rate >= 16
            ? COLORS.amber
            : COLORS.navy;
        return `
          <g>
            <rect x="${x}" y="${y}" width="${barW}" height="${Math.max(2, h)}" rx="4" fill="${fill}" />
            <text x="${x + barW / 2}" y="${y - 6}" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">${fmtPct(item.rate)}</text>
            <text x="${x + barW / 2}" y="${padT + plotH + 16}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">${item.key}</text>
            <text x="${x + barW / 2}" y="${padT + plotH + 30}" text-anchor="middle" font-size="10" fill="${COLORS.slate}">n=${item.total}</text>
          </g>`;
      })
      .join("");

    el.innerHTML = `<svg viewBox="0 0 ${width} ${height}">${gridLines}${barsSvg}</svg>`;
  }

  function renderPage1(rows) {
    const total = rows.length;
    const leavers = rows.reduce((acc, r) => acc + r.AttritionFlag, 0);
    const rate = total ? (leavers / total) * 100 : 0;
    const activeHighCrit = rows.filter(
      (r) => r.Attrition === "No" && (r.RiskTier === "High" || r.RiskTier === "Critical")
    );
    const payrollAtRisk = activeHighCrit.reduce((acc, r) => acc + r.MonthlyIncome * 12, 0);
    const avgInc = total ? rows.reduce((acc, r) => acc + r.MonthlyIncome, 0) / total : 0;

    renderKpis("p1-kpis", [
      { label: "Total Headcount", value: total.toLocaleString(), sub: `${total - leavers} active / ${leavers} leavers` },
      { label: "Attrition Rate", value: fmtPct(rate), sub: "Company baseline: 16.1%", tone: rate > 20 ? "danger" : "warning" },
      { label: "Active Watchlist (High/Crit)", value: activeHighCrit.length.toLocaleString(), sub: "Flagged by Logistic Regression", tone: "warning" },
      { label: "At-Risk Active Payroll", value: fmtMoney(payrollAtRisk), sub: "Annualized pay of flagged active staff", tone: "danger" },
      { label: "Avg Monthly Income", value: fmtMoney(avgInc), sub: "Q1 cutoff <= $2,911/mo", tone: "success" },
    ]);

    const deptStats = groupStats(rows, (r) => r.Department).sort((a, b) => b.rate - a.rate);
    renderHorizontalBars("p1-dept-chart", deptStats, {
      onClickAttr: true,
      onClick: (dept) => {
        state.dept = state.dept === dept ? "ALL" : dept;
        els.dept.value = state.dept;
        renderAll();
      },
    });

    const tenureStats = groupStats(rows, (r) => r.TenureBand, ["0-1 yr", "2-3 yrs", "4-5 yrs", "6-10 yrs", "11+ yrs"]);
    renderVerticalBars("p1-tenure-chart", tenureStats);

    const ageStats = groupStats(rows, (r) => r.AgeBand, ["18-25", "26-35", "36-45", "46-60"]);
    renderVerticalBars("p1-age-chart", ageStats);

    const travelStats = groupStats(rows, (r) => r.BusinessTravel, ["Travel_Frequently", "Travel_Rarely", "Non-Travel"]);
    const maritalStats = groupStats(rows, (r) => `Status: ${r.MaritalStatus}`);
    renderHorizontalBars("p1-travel-chart", [...travelStats, ...maritalStats], { labelW: 165 });
  }

  function renderPage2(rows) {
    const otYes = rows.filter((r) => r.OverTime === "Yes");
    const otNo = rows.filter((r) => r.OverTime === "No");
    const rateYes = otYes.length ? (otYes.reduce((a, r) => a + r.AttritionFlag, 0) / otYes.length) * 100 : 0;
    const rateNo = otNo.length ? (otNo.reduce((a, r) => a + r.AttritionFlag, 0) / otNo.length) * 100 : 0;
    const mult = rateNo > 0 ? rateYes / rateNo : 0;

    const q1Ot = rows.filter((r) => r.IncomeQuartileNum === 1 && r.OverTime === "Yes");
    const q1OtRate = q1Ot.length ? (q1Ot.reduce((a, r) => a + r.AttritionFlag, 0) / q1Ot.length) * 100 : 0;

    renderKpis("p2-kpis", [
      { label: "Overtime Attrition Rate", value: fmtPct(rateYes), sub: `${otYes.reduce((a, r) => a + r.AttritionFlag, 0)}/${otYes.length} employees`, tone: "danger" },
      { label: "Non-Overtime Attrition Rate", value: fmtPct(rateNo), sub: `${otNo.reduce((a, r) => a + r.AttritionFlag, 0)}/${otNo.length} employees`, tone: "success" },
      { label: "Overtime Risk Multiplier", value: `${mult.toFixed(1)}x`, sub: "Relative attrition hazard", tone: "warning" },
      { label: "Q1 + Overtime Hotspot", value: fmtPct(q1OtRate), sub: `${q1Ot.reduce((a, r) => a + r.AttritionFlag, 0)}/${q1Ot.length} low-income OT staff`, tone: "danger" },
    ]);

    const quartiles = ["Q1 (Lowest)", "Q2 (Lower-Mid)", "Q3 (Upper-Mid)", "Q4 (Highest)"];
    const totalLeavers = Math.max(1, rows.reduce((a, r) => a + r.AttritionFlag, 0));

    let hmHtml = `<table class="heatmap-table"><thead><tr><th class="row-head">Income Quartile</th><th>OverTime: No</th><th>OverTime: Yes</th><th>Overtime Penalty</th></tr></thead><tbody>`;
    const penaltyData = [];

    quartiles.forEach((q) => {
      const noRows = rows.filter((r) => r.IncomeQuartile === q && r.OverTime === "No");
      const yesRows = rows.filter((r) => r.IncomeQuartile === q && r.OverTime === "Yes");
      const noLeav = noRows.reduce((a, r) => a + r.AttritionFlag, 0);
      const yesLeav = yesRows.reduce((a, r) => a + r.AttritionFlag, 0);
      const noRate = noRows.length ? (noLeav / noRows.length) * 100 : 0;
      const yesRate = yesRows.length ? (yesLeav / yesRows.length) * 100 : 0;
      const cNo = heatColor(noRate);
      const cYes = heatColor(yesRate);
      const diff = yesRate - noRate;

      penaltyData.push({ key: q, noRate, yesRate, diff });
      hmHtml += `
        <tr>
          <th class="row-head">${q}</th>
          <td class="heatmap-cell clickable" data-q="${q}" data-ot="No" style="background:${cNo.bg};color:${cNo.fg}">
            ${fmtPct(noRate)}<span class="heatmap-sub">${noLeav}/${noRows.length} (${((noLeav / totalLeavers) * 100).toFixed(1)}% of exits)</span>
          </td>
          <td class="heatmap-cell clickable" data-q="${q}" data-ot="Yes" style="background:${cYes.bg};color:${cYes.fg}">
            ${fmtPct(yesRate)}<span class="heatmap-sub">${yesLeav}/${yesRows.length} (${((yesLeav / totalLeavers) * 100).toFixed(1)}% of exits)</span>
          </td>
          <td class="heatmap-cell" style="background:#f8fafc;color:${diff >= 25 ? COLORS.crimson : "#0f172a"}">
            ${diff >= 0 ? "+" : ""}${diff.toFixed(1)} pp
          </td>
        </tr>`;
    });
    hmHtml += "</tbody></table>";
    const hmWrap = document.getElementById("p2-quartile-ot-heatmap");
    hmWrap.innerHTML = hmHtml;
    hmWrap.querySelectorAll(".heatmap-cell.clickable").forEach((cell) => {
      cell.addEventListener("click", () => {
        const q = cell.dataset.q;
        const ot = cell.dataset.ot;
        const already = state.quartile === q && state.overtime === ot;
        state.quartile = already ? "ALL" : q;
        state.overtime = already ? "ALL" : ot;
        els.quartile.value = state.quartile;
        els.overtime.value = state.overtime;
        renderAll();
      });
    });

    // Workforce share vs Leaver share chart
    const wfNo = rows.length ? (otNo.length / rows.length) * 100 : 0;
    const wfYes = rows.length ? (otYes.length / rows.length) * 100 : 0;
    const lvNo = (otNo.reduce((a, r) => a + r.AttritionFlag, 0) / totalLeavers) * 100;
    const lvYes = (otYes.reduce((a, r) => a + r.AttritionFlag, 0) / totalLeavers) * 100;

    const otShareEl = document.getElementById("p2-ot-share-chart");
    otShareEl.innerHTML = `
      <svg viewBox="0 0 520 220">
        <text x="120" y="20" text-anchor="middle" font-size="12" font-weight="700" fill="${COLORS.slate}">% of Workforce</text>
        <text x="370" y="20" text-anchor="middle" font-size="12" font-weight="700" fill="${COLORS.amber}">% of All Leavers</text>
        <rect x="45" y="45" width="70" height="${wfNo * 1.4}" rx="4" fill="${COLORS.slate}" />
        <text x="80" y="38" text-anchor="middle" font-size="11.5" font-weight="700">${fmtPct(wfNo)}</text>
        <text x="80" y="198" text-anchor="middle" font-size="11" font-weight="600">No OT</text>
        <rect x="135" y="${45 + (100 - wfYes) * 0.8}" width="70" height="${wfYes * 1.4}" rx="4" fill="${COLORS.navy}" />
        <text x="170" y="${38 + (100 - wfYes) * 0.8}" text-anchor="middle" font-size="11.5" font-weight="700">${fmtPct(wfYes)}</text>
        <text x="170" y="198" text-anchor="middle" font-size="11" font-weight="600">Works OT</text>

        <rect x="295" y="${45 + (100 - lvNo) * 0.8}" width="70" height="${lvNo * 1.4}" rx="4" fill="#94A3B8" />
        <text x="330" y="${38 + (100 - lvNo) * 0.8}" text-anchor="middle" font-size="11.5" font-weight="700">${fmtPct(lvNo)}</text>
        <text x="330" y="198" text-anchor="middle" font-size="11" font-weight="600">No OT</text>
        <rect x="385" y="${45 + (100 - lvYes) * 0.8}" width="70" height="${lvYes * 1.4}" rx="4" fill="${COLORS.crimson}" />
        <text x="420" y="${38 + (100 - lvYes) * 0.8}" text-anchor="middle" font-size="11.5" font-weight="700">${fmtPct(lvYes)}</text>
        <text x="420" y="198" text-anchor="middle" font-size="11" font-weight="600">Works OT</text>
      </svg>`;

    // Dumbbell penalty SVG
    const w = 980;
    const h = 195;
    const padL = 150;
    const padR = 70;
    const span = w - padL - padR;
    const maxX = 68;
    const rowsSvg = penaltyData
      .map((d, i) => {
        const y = 32 + i * 38;
        const xNo = padL + (d.noRate / maxX) * span;
        const xYes = padL + (d.yesRate / maxX) * span;
        return `
          <text x="${padL - 12}" y="${y + 4}" text-anchor="end" font-size="12" font-weight="700" fill="#1E293B">${d.key}</text>
          <line x1="${xNo}" y1="${y}" x2="${xYes}" y2="${y}" stroke="#94A3B8" stroke-width="3.5" />
          <circle cx="${xNo}" cy="${y}" r="7" fill="${COLORS.navy}" />
          <circle cx="${xYes}" cy="${y}" r="7" fill="${COLORS.crimson}" />
          <text x="${xNo - 12}" y="${y + 4}" text-anchor="end" font-size="11" font-weight="700" fill="${COLORS.navy}">${fmtPct(d.noRate)}</text>
          <text x="${xYes + 12}" y="${y + 4}" text-anchor="start" font-size="11" font-weight="700" fill="${COLORS.crimson}">${fmtPct(d.yesRate)}</text>
          <text x="${(xNo + xYes) / 2}" y="${y - 10}" text-anchor="middle" font-size="11" font-weight="700" fill="${d.diff >= 25 ? COLORS.crimson : "#334155"}">+${d.diff.toFixed(1)} pp</text>`;
      })
      .join("");
    document.getElementById("p2-penalty-chart").innerHTML = `<svg viewBox="0 0 ${w} ${h}">${rowsSvg}</svg>`;
  }

  function renderPage3(rows) {
    const roles = groupStats(rows, (r) => r.JobRole).sort((a, b) => b.rate - a.rate);

    // Heatmap 1: JobRole x OverTime
    let h1 = `<table class="heatmap-table"><thead><tr><th class="row-head">Job Role</th><th>OverTime: No</th><th>OverTime: Yes</th><th>Overall</th></tr></thead><tbody>`;
    roles.forEach((roleObj) => {
      const role = roleObj.key;
      const noRows = rows.filter((r) => r.JobRole === role && r.OverTime === "No");
      const yesRows = rows.filter((r) => r.JobRole === role && r.OverTime === "Yes");
      const rNo = noRows.length ? (noRows.reduce((a, r) => a + r.AttritionFlag, 0) / noRows.length) * 100 : null;
      const rYes = yesRows.length ? (yesRows.reduce((a, r) => a + r.AttritionFlag, 0) / yesRows.length) * 100 : null;
      const cNo = rNo !== null ? heatColor(rNo) : { bg: "#f8fafc", fg: "#64748b" };
      const cYes = rYes !== null ? heatColor(rYes) : { bg: "#f8fafc", fg: "#64748b" };
      h1 += `
        <tr>
          <th class="row-head">${role}</th>
          <td class="heatmap-cell" style="background:${cNo.bg};color:${cNo.fg}">${rNo !== null ? fmtPct(rNo) : "—"}<span class="heatmap-sub">n=${noRows.length}</span></td>
          <td class="heatmap-cell" style="background:${cYes.bg};color:${cYes.fg}">${rYes !== null ? fmtPct(rYes) : "—"}<span class="heatmap-sub">n=${yesRows.length}</span></td>
          <td class="heatmap-cell" style="background:#f8fafc;color:#0f172a">${fmtPct(roleObj.rate)}<span class="heatmap-sub">${roleObj.leavers}/${roleObj.total}</span></td>
        </tr>`;
    });
    h1 += "</tbody></table>";
    document.getElementById("p3-role-ot-heatmap").innerHTML = h1;

    // Heatmap 2: JobSatisfaction (1-4) x WorkLifeBalance (1-4)
    let h2 = `<table class="heatmap-table"><thead><tr><th class="row-head">Job Satisfaction \\ WLB</th><th>1 (Bad)</th><th>2 (Good)</th><th>3 (Better)</th><th>4 (Best)</th></tr></thead><tbody>`;
    [1, 2, 3, 4].forEach((js) => {
      h2 += `<tr><th class="row-head">Job Sat: ${js}</th>`;
      [1, 2, 3, 4].forEach((wlb) => {
        const sub = rows.filter((r) => r.JobSatisfaction === js && r.WorkLifeBalance === wlb);
        const leav = sub.reduce((a, r) => a + r.AttritionFlag, 0);
        const rate = sub.length ? (leav / sub.length) * 100 : null;
        const c = rate !== null ? heatColor(rate) : { bg: "#f8fafc", fg: "#64748b" };
        h2 += `<td class="heatmap-cell" style="background:${c.bg};color:${c.fg}">${rate !== null ? fmtPct(rate) : "—"}<span class="heatmap-sub">${leav}/${sub.length}</span></td>`;
      });
      h2 += "</tr>";
    });
    h2 += "</tbody></table>";
    document.getElementById("p3-sat-wlb-heatmap").innerHTML = h2;

    renderHorizontalBars("p3-role-rank-chart", roles, {
      labelW: 195,
      onClickAttr: true,
      onClick: (role) => {
        state.role = state.role === role ? "ALL" : role;
        els.role.value = state.role;
        renderAll();
      },
    });
  }

  function renderPage4(rows) {
    const hm = DATA.holdout_metrics;
    const cv = DATA.cv_metrics;
    const activeWatchlist = rows
      .filter((r) => r.Attrition === "No")
      .sort((a, b) => b.AttritionProb - a.AttritionProb);
    const highCritCount = activeWatchlist.filter(
      (r) => r.RiskTier === "Critical" || r.RiskTier === "High"
    ).length;

    renderKpis("p4-kpis", [
      { label: "Holdout ROC-AUC", value: hm.roc_auc.toFixed(2), sub: `Exact: ${hm.roc_auc.toFixed(4)} (20% split)` },
      { label: "Leaver Recall", value: `${Math.round(hm.recall_leavers * 100)}%`, sub: `${hm.confusion_matrix.tp}/${hm.test_leavers} test leavers caught`, tone: "warning" },
      { label: "5-Fold CV ROC-AUC", value: cv.roc_auc_mean.toFixed(2), sub: `Mean CV Recall: ${(cv.recall_mean * 100).toFixed(1)}%`, tone: "success" },
      { label: "Filtered High/Critical Staff", value: highCritCount.toLocaleString(), sub: "Active employees with P(leave) >= 0.50", tone: "danger" },
    ]);

    // ROC Curve SVG
    const roc = DATA.roc_curve;
    const w = 520;
    const h = 235;
    const pad = 42;
    const pw = 210;
    const ph = 170;
    const pts = roc.fpr
      .map((x, idx) => `${pad + x * pw},${24 + ph - roc.tpr[idx] * ph}`)
      .join(" ");

    const tiers = ["Low", "Medium", "High", "Critical"];
    const tierStats = groupStats(rows, (r) => r.RiskTier, tiers);
    const tierColors = { Low: COLORS.teal, Medium: COLORS.blue, High: COLORS.amber, Critical: COLORS.crimson };

    const tierBars = tierStats
      .map((t, idx) => {
        const bx = 305 + idx * 52;
        const bh = Math.max(2, (t.rate / 62) * ph);
        const by = 24 + ph - bh;
        return `
          <rect x="${bx}" y="${by}" width="36" height="${bh}" rx="4" fill="${tierColors[t.key]}" />
          <text x="${bx + 18}" y="${by - 6}" text-anchor="middle" font-size="10.5" font-weight="700">${fmtPct(t.rate)}</text>
          <text x="${bx + 18}" y="${24 + ph + 15}" text-anchor="middle" font-size="10.5" font-weight="600">${t.key}</text>
          <text x="${bx + 18}" y="${24 + ph + 28}" text-anchor="middle" font-size="9.5" fill="${COLORS.slate}">n=${t.total}</text>`;
      })
      .join("");

    document.getElementById("p4-roc-tier-box").innerHTML = `
      <svg viewBox="0 0 ${w} ${h}">
        <rect x="${pad}" y="24" width="${pw}" height="${ph}" fill="#f8fafc" stroke="${COLORS.grid}" />
        <line x1="${pad}" y1="${24 + ph}" x2="${pad + pw}" y2="24" stroke="${COLORS.slate}" stroke-dasharray="4 3" />
        <polyline fill="none" stroke="${COLORS.navy}" stroke-width="2.6" points="${pts}" />
        <text x="${pad + pw / 2}" y="16" text-anchor="middle" font-size="11.5" font-weight="700" fill="${COLORS.navy}">Holdout ROC (AUC = ${hm.roc_auc.toFixed(2)})</text>
        <text x="${400}" y="16" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0F172A">Observed Attrition by Risk Tier</text>
        ${tierBars}
      </svg>`;

    // Feature Odds Drivers
    const topPos = DATA.feature_odds.filter((f) => f.coefficient > 0).slice(0, 5);
    const topNeg = DATA.feature_odds.filter((f) => f.coefficient < 0).slice(0, 5);
    const drivers = [...topPos, ...topNeg].sort((a, b) => b.coefficient - a.coefficient);
    const dw = 540;
    const dh = drivers.length * 24 + 26;
    const midX = 310;
    const maxAbs = Math.max(...drivers.map((d) => Math.abs(d.coefficient))) * 1.3;
    const drvSvg = drivers
      .map((d, i) => {
        const y = 14 + i * 24;
        const bw = (Math.abs(d.coefficient) / maxAbs) * 155;
        const x = d.coefficient >= 0 ? midX : midX - bw;
        const fill = d.coefficient >= 0 ? COLORS.crimson : COLORS.teal;
        const txtX = d.coefficient >= 0 ? midX + bw + 6 : midX - bw - 6;
        const anchor = d.coefficient >= 0 ? "start" : "end";
        return `
          <text x="175" y="${y + 13}" text-anchor="end" font-size="11" font-weight="600" fill="#1E293B">${d.feature}</text>
          <rect x="${x}" y="${y + 2}" width="${bw}" height="15" rx="3" fill="${fill}" />
          <text x="${txtX}" y="${y + 13}" text-anchor="${anchor}" font-size="10.5" font-weight="700" fill="#0F172A">OR ${d.odds_ratio.toFixed(2)}x</text>`;
      })
      .join("");
    document.getElementById("p4-drivers-chart").innerHTML = `<svg viewBox="0 0 ${dw} ${dh}"><line x1="${midX}" y1="10" x2="${midX}" y2="${dh - 10}" stroke="#334155" />${drvSvg}</svg>`;

    // Watchlist Table
    const q = state.search.trim().toLowerCase();
    const filteredList = activeWatchlist.filter((r) => {
      if (!q) return true;
      return (
        String(r.EmployeeNumber).includes(q) ||
        r.JobRole.toLowerCase().includes(q) ||
        r.Department.toLowerCase().includes(q)
      );
    });

    const tbody = document.querySelector("#p4-watchlist-table tbody");
    tbody.innerHTML = filteredList
      .slice(0, 75)
      .map((r) => {
        const action =
          r.IncomeQuartileNum === 1 && r.OverTime === "Yes"
            ? "Immediate Q1 Pay Review + OT Cap"
            : r.OverTime === "Yes"
            ? "Overtime Cap & Workload Rebalance"
            : r.IncomeQuartileNum === 1
            ? "Lowest-Quartile Compensation Review"
            : "Manager Stay Interview";
        const badgeCls = `badge-${r.RiskTier.toLowerCase()}`;
        const probPct = (r.AttritionProb * 100).toFixed(1);
        const barCol =
          r.RiskTier === "Critical"
            ? COLORS.crimson
            : r.RiskTier === "High"
            ? COLORS.amber
            : r.RiskTier === "Medium"
            ? COLORS.blue
            : COLORS.teal;
        return `
          <tr>
            <td><strong>#${r.EmployeeNumber}</strong></td>
            <td>${r.Department}</td>
            <td>${r.JobRole}</td>
            <td>${r.IncomeQuartile}</td>
            <td>${fmtMoney(r.MonthlyIncome)}</td>
            <td><strong>${r.OverTime}</strong></td>
            <td>${r.YearsAtCompany} yrs</td>
            <td>
              <span class="prob-bar-wrap">
                <span class="prob-track"><span class="prob-fill" style="width:${probPct}%;background:${barCol}"></span></span>
                <strong>${probPct}%</strong>
              </span>
            </td>
            <td><span class="badge ${badgeCls}">${r.RiskTier}</span></td>
            <td>${action}</td>
          </tr>`;
      })
      .join("");
  }

  function renderPage5(rows) {
    const otEff = Number(els.simOtEff.value) / 100;
    const payLiftPp = Number(els.simPayLift.value) / 100;
    const repMult = Number(els.simRepMult.value) / 100;

    document.getElementById("sim-ot-eff-val").textContent = `${Math.round(otEff * 100)}%`;
    document.getElementById("sim-pay-lift-val").textContent = `${(payLiftPp * 100).toFixed(1)} pp`;
    document.getElementById("sim-rep-mult-val").textContent = `${Math.round(repMult * 100)}%`;

    // Observe baseline rates on full dataset for realistic rate anchors
    const all = DATA.employees;
    const q1NoOtRate = (() => {
      const s = all.filter((r) => r.IncomeQuartileNum === 1 && r.OverTime === "No");
      return s.reduce((a, r) => a + r.AttritionFlag, 0) / s.length;
    })();
    const nonQ1NoOtRate = (() => {
      const s = all.filter((r) => r.IncomeQuartileNum > 1 && r.OverTime === "No");
      return s.reduce((a, r) => a + r.AttritionFlag, 0) / s.length;
    })();

    const segmentDefs = [
      {
        name: "Priority 1: Q1 Pay Review + Overtime Cap",
        filter: (r) => r.IncomeQuartileNum === 1 && r.OverTime === "Yes",
      },
      {
        name: "Priority 3: Overtime Cap & Workload Rebalance",
        filter: (r) => r.IncomeQuartileNum > 1 && r.OverTime === "Yes",
      },
      {
        name: "Priority 2: Q1 Pay Review Only",
        filter: (r) => r.IncomeQuartileNum === 1 && r.OverTime === "No",
      },
      {
        name: "Baseline: Non-Q1 & No Overtime",
        filter: (r) => r.IncomeQuartileNum > 1 && r.OverTime === "No",
      },
    ];

    const segRows = segmentDefs.map((def) => {
      const sub = rows.filter(def.filter);
      const active = sub.filter((r) => r.Attrition === "No");
      const histRate = sub.length ? sub.reduce((a, r) => a + r.AttritionFlag, 0) / sub.length : 0;
      const highCrit = active.filter((r) => r.RiskTier === "High" || r.RiskTier === "Critical").length;
      const avgPay = sub.length ? sub.reduce((a, r) => a + r.MonthlyIncome, 0) / sub.length : 0;
      const repCost = avgPay * 12 * repMult;
      const baselineExits = active.length * histRate;

      let avoided = 0;
      if (def.name.startsWith("Priority 1")) {
        const otGap = Math.max(0, histRate - q1NoOtRate);
        avoided = active.length * Math.min(histRate - nonQ1NoOtRate, otGap * otEff + payLiftPp);
      } else if (def.name.startsWith("Priority 3")) {
        const otGap = Math.max(0, histRate - nonQ1NoOtRate);
        avoided = active.length * otGap * otEff;
      } else if (def.name.startsWith("Priority 2")) {
        avoided = active.length * Math.min(Math.max(0, histRate - nonQ1NoOtRate), payLiftPp);
      }

      const savings = avoided * repCost;
      return {
        name: def.name,
        activeCount: active.length,
        histPct: histRate * 100,
        highCrit,
        avgPay,
        baselineExits,
        avoided,
        savings,
      };
    });

    const totalAvoided = segRows.reduce((a, s) => a + s.avoided, 0);
    const totalSavings = segRows.reduce((a, s) => a + s.savings, 0);
    const totalActive = segRows.reduce((a, s) => a + s.activeCount, 0);
    const totalBaseline = segRows.reduce((a, s) => a + s.baselineExits, 0);
    const postRate = totalActive ? ((totalBaseline - totalAvoided) / totalActive) * 100 : 0;

    renderKpis("p5-kpis", [
      { label: "Active Workforce in Scope", value: totalActive.toLocaleString(), sub: "Filtered active employees" },
      { label: "Projected Exits Avoided", value: `${totalAvoided.toFixed(1)} / yr`, sub: `Down from ${totalBaseline.toFixed(1)} expected exits`, tone: "success" },
      { label: "Projected Gross Savings", value: fmtMoney(totalSavings), sub: `${Math.round(repMult * 100)}% annual pay replacement benchmark`, tone: "success" },
      { label: "Post-Policy Projected Attrition", value: fmtPct(postRate), sub: `Baseline expected: ${fmtPct(totalActive ? (totalBaseline / totalActive) * 100 : 0)}`, tone: "warning" },
    ]);

    const chartItems = segRows
      .filter((s) => !s.name.startsWith("Baseline"))
      .map((s) => ({
        key: s.name.replace(/^Priority \d: /, ""),
        rate: s.avoided,
        leavers: Math.round(s.avoided),
        total: s.activeCount,
        savings: s.savings,
      }));

    const chartEl = document.getElementById("p5-savings-chart");
    const maxV = Math.max(10, ...chartItems.map((c) => c.rate)) * 1.25;
    const barColors = [COLORS.crimson, COLORS.amber, COLORS.blue];
    const barsSvg = chartItems
      .map((item, i) => {
        const y = 20 + i * 54;
        const w = (item.rate / maxV) * 240;
        return `
          <text x="195" y="${y + 18}" text-anchor="end" font-size="11.5" font-weight="700" fill="#1E293B">${item.key}</text>
          <rect x="205" y="${y + 4}" width="${Math.max(2, w)}" height="24" rx="4" fill="${barColors[i]}" />
          <text x="${213 + w}" y="${y + 20}" font-size="11.5" font-weight="700" fill="#0F172A">${item.rate.toFixed(1)} exits (${fmtMoney(item.savings)})</text>`;
      })
      .join("");
    chartEl.innerHTML = `<svg viewBox="0 0 560 190">${barsSvg}</svg>`;

    const tbody = document.querySelector("#p5-segment-table tbody");
    tbody.innerHTML = segRows
      .map(
        (s) => `
      <tr>
        <td><strong>${s.name}</strong></td>
        <td>${s.activeCount}</td>
        <td>${fmtPct(s.histPct)}</td>
        <td>${s.highCrit}</td>
        <td>${fmtMoney(s.avgPay)}</td>
        <td>${s.baselineExits.toFixed(1)}</td>
        <td><strong style="color:${COLORS.teal}">${s.avoided.toFixed(1)}</strong></td>
        <td><strong>${fmtMoney(s.savings)}</strong></td>
      </tr>`
      )
      .join("");
  }

  function renderAll() {
    const rows = getFilteredEmployees();
    els.pill.textContent = `Showing ${rows.length.toLocaleString()} / ${DATA.employees.length.toLocaleString()} employees`;
    renderPage1(rows);
    renderPage2(rows);
    renderPage3(rows);
    renderPage4(rows);
    renderPage5(rows);
  }

  function bindEvents() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".dashboard-page").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        state.activePage = btn.dataset.page;
        document.getElementById(state.activePage).classList.add("active");
      });
    });

    [
      ["dept", "dept"],
      ["role", "role"],
      ["overtime", "overtime"],
      ["quartile", "quartile"],
      ["risk", "risk"],
      ["status", "status"],
    ].forEach(([elKey, stateKey]) => {
      els[elKey].addEventListener("change", () => {
        state[stateKey] = els[elKey].value;
        renderAll();
      });
    });

    els.search.addEventListener("input", () => {
      state.search = els.search.value;
      renderPage4(getFilteredEmployees());
    });

    els.resetBtn.addEventListener("click", () => {
      state.dept = "ALL";
      state.role = "ALL";
      state.overtime = "ALL";
      state.quartile = "ALL";
      state.risk = "ALL";
      state.status = "ALL";
      state.search = "";
      els.dept.value = "ALL";
      els.role.value = "ALL";
      els.overtime.value = "ALL";
      els.quartile.value = "ALL";
      els.risk.value = "ALL";
      els.status.value = "ALL";
      els.search.value = "";
      renderAll();
    });

    [els.simOtEff, els.simPayLift, els.simRepMult].forEach((slider) => {
      slider.addEventListener("input", () => renderPage5(getFilteredEmployees()));
    });
  }

  populateSlicerOptions();
  bindEvents();
  renderAll();
})();
