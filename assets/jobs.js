// Renders one role's job list (data/<role>.json) into the page.
// Data format: rules/job-data-rules.md and schema/jobs.schema.json.
(() => {
  "use strict";

  const TZ = "Asia/Yerevan";            // all times are shown in Armenian time
  const RUN_HOURS_UTC = [14];            // 18:00 in Yerevan (UTC+4)
  const SOON_DAYS = 7;                  // deadline within this many days is highlighted

  const role = document.body.dataset.role;
  const $ = (sel) => document.querySelector(sel);
  const listEl = $("#list");
  const state = { data: null, q: "", status: "open", mode: "", minScore: 0, sort: "newest" };

  // ---------- helpers ----------
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const safeUrl = (u) => (typeof u === "string" && /^https?:\/\//i.test(u) ? u : null);
  const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return ""; } };

  const fmt = (iso, opts) => new Intl.DateTimeFormat("en-GB", { timeZone: TZ, ...opts }).format(new Date(iso));
  const fmtDateTime = (iso) => fmt(iso, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: false });
  const fmtDay = (ymd) => new Intl.DateTimeFormat("en-GB", { timeZone: "UTC", day: "numeric", month: "short", year: "numeric" }).format(new Date(ymd + "T00:00:00Z"));
  const todayYmd = () => new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(new Date());
  const ymdOf = (iso) => new Intl.DateTimeFormat("en-CA", { timeZone: TZ }).format(new Date(iso));
  const daysBetween = (fromYmd, toYmd) => Math.round((Date.parse(toYmd + "T00:00:00Z") - Date.parse(fromYmd + "T00:00:00Z")) / 864e5);

  function relDay(ymd) {
    const d = daysBetween(ymd, todayYmd());
    if (d === 0) return "Today";
    if (d === 1) return "Yesterday";
    return new Intl.DateTimeFormat("en-GB", { timeZone: "UTC", weekday: "long", day: "numeric", month: "long" }).format(new Date(ymd + "T00:00:00Z"));
  }

  function nextRun() {
    const now = new Date();
    for (let add = 0; add < 2; add++) {
      for (const h of RUN_HOURS_UTC) {
        const t = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + add, h));
        if (t > now) return t;
      }
    }
  }

  function deadlineInfo(job) {
    if (!job.deadline_date) return null;
    const left = daysBetween(todayYmd(), job.deadline_date);
    if (left < 0) return { cls: "past", text: "Closed" };
    if (left === 0) return { cls: "soon", text: "Closes today" };
    if (left <= SOON_DAYS) return { cls: "soon", text: `Closes in ${left} day${left === 1 ? "" : "s"}` };
    return { cls: "", text: null };
  }

  const isExpired = (j) => j.status === "expired"
    || (j.deadline_date && j.deadline_date < todayYmd())
    || Date.now() - Date.parse(j.last_seen_at) >= 14 * 864e5;
  const isClosingSoon = (j) => !isExpired(j) && deadlineInfo(j)?.cls === "soon";

  // ---------- rendering ----------
  function scoreBadge(score) {
    if (typeof score !== "number") return `<div class="score na" title="No match score">–</div>`;
    const cls = score >= 80 ? "hi" : score >= 60 ? "mid" : "lo";
    return `<div class="score ${cls}" title="Match score ${score}/100">${score}</div>`;
  }

  function actions(job) {
    const off = safeUrl(job.links?.official);
    const sec = safeUrl(job.links?.secondary);
    const out = [];
    if (off) out.push(`<a class="btn primary" href="${esc(off)}" target="_blank" rel="noopener noreferrer">Apply on company site<span class="via">${esc(host(off))}</span></a>`);
    if (sec) out.push(`<a class="btn ${off ? "secondary" : "primary"}" href="${esc(sec)}" target="_blank" rel="noopener noreferrer">${off ? "Also posted on" : "Apply via"}<span class="via">${esc(job.source || host(sec))}</span></a>`);
    return out.join("");
  }

  function card(job) {
    const expired = isExpired(job);
    const isNew = !expired && job.status === "new";
    const dl = deadlineInfo(job);

    const badges = [
      isNew ? `<span class="badge new">New</span>` : "",
      expired ? `<span class="badge expired">Expired</span>` : "",
      !expired && job.reopened_at ? `<span class="badge reopened" title="Reposted after it had expired">Reopened</span>` : "",
      job.work_mode ? `<span class="badge mode">${esc(job.work_mode)}</span>` : "",
    ].join("");

    const meta = [
      `<span class="company">${esc(job.company)}</span>`,
      job.location ? `<span>📍 ${esc(job.location)}</span>` : "",
      job.employment_type ? `<span>${esc(job.employment_type)}</span>` : "",
      job.salary ? `<span class="salary">💰 ${esc(job.salary)}</span>` : "",
    ].join("");

    const dates = [
      `<span class="date">Found <b>${esc(fmtDateTime(job.found_at))}</b></span>`,
      `<span class="date">Posted <b>${job.posted_date ? esc(fmtDay(job.posted_date)) : "not shown"}</b></span>`,
      job.deadline_date
        ? `<span class="date ${dl.cls}">Deadline <b>${esc(fmtDay(job.deadline_date))}</b>${dl.text ? ` · ${esc(dl.text)}` : ""}</span>`
        : `<span class="date">Deadline <b>not shown</b></span>`,
    ].join("");

    const chips = [
      ...(job.reasons || []).map((r) => `<span class="chip yes">${esc(r)}</span>`),
      ...(job.missing || []).map((m) => `<span class="chip no">${esc(m)}</span>`),
    ].join("");

    return `
      <article class="job${isNew ? " is-new" : ""}${expired ? " is-expired" : ""}">
        ${scoreBadge(job.score)}
        <div>
          <div class="title-row"><h3 class="title">${esc(job.title)}</h3>${badges}</div>
          <div class="meta">${meta}</div>
          <div class="dates">${dates}</div>
          ${chips ? `<div class="chips">${chips}</div>` : ""}
        </div>
        <div class="actions">${actions(job)}</div>
      </article>`;
  }

  function filtered() {
    const q = state.q.trim().toLowerCase();
    let jobs = state.data.jobs.filter((j) => {
      const expired = isExpired(j);
      if (state.status === "open" && expired) return false;
      if (state.status === "new" && (expired || j.status !== "new")) return false;
      if (state.status === "soon" && !isClosingSoon(j)) return false;
      if (state.status === "expired" && !expired) return false;
      if (state.mode && j.work_mode !== state.mode) return false;
      if (state.minScore && (j.score ?? 0) < state.minScore) return false;
      if (q) {
        const hay = [j.title, j.company, j.location, j.source, j.salary, ...(j.reasons || [])].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const byFound = (a, b) => b.found_at.localeCompare(a.found_at);
    if (state.sort === "score") jobs.sort((a, b) => (b.score ?? -1) - (a.score ?? -1) || byFound(a, b));
    else if (state.sort === "deadline") jobs.sort((a, b) => (a.deadline_date || "9999").localeCompare(b.deadline_date || "9999") || byFound(a, b));
    else jobs.sort(byFound);
    return jobs;
  }

  function render() {
    const jobs = filtered();
    $("#count").textContent = `${jobs.length} job${jobs.length === 1 ? "" : "s"} shown`;

    if (!state.data.jobs.length) {
      listEl.innerHTML = `<div class="notice">No jobs yet. Results appear here after the next search at <b>${esc(fmtDateTime(nextRun().toISOString()))}</b>.</div>`;
      return;
    }
    if (!jobs.length) {
      listEl.innerHTML = `<div class="notice">No jobs match these filters.</div>`;
      return;
    }

    if (state.sort !== "newest") {
      listEl.innerHTML = jobs.map(card).join("");
      return;
    }
    // Newest first, grouped by the day the job was found
    let html = "", day = null;
    for (const j of jobs) {
      const d = ymdOf(j.found_at);
      if (d !== day) { day = d; html += `<div class="group-head">${esc(relDay(d))}</div>`; }
      html += card(j);
    }
    listEl.innerHTML = html;
  }

  function renderHeader() {
    const d = state.data;
    const jobs = d.jobs;
    $("#last-run").textContent = d.last_search_at ? fmtDateTime(d.last_search_at) : "not yet";
    $("#next-run").textContent = fmtDateTime(nextRun().toISOString());
    $("#n-new").textContent = jobs.filter((j) => !isExpired(j) && j.status === "new").length;
    $("#n-open").textContent = jobs.filter((j) => !isExpired(j)).length;
    $("#n-soon").textContent = jobs.filter(isClosingSoon).length;
    $("#n-top").textContent = jobs.filter((j) => !isExpired(j) && (j.score ?? 0) >= 80).length;
  }

  // ---------- events ----------
  function bind() {
    $("#q").addEventListener("input", (e) => { state.q = e.target.value; render(); });
    $("#status").addEventListener("change", (e) => { state.status = e.target.value; render(); });
    $("#mode").addEventListener("change", (e) => { state.mode = e.target.value; render(); });
    $("#score").addEventListener("change", (e) => { state.minScore = +e.target.value; render(); });
    $("#sort").addEventListener("change", (e) => { state.sort = e.target.value; render(); });
    // Stat tiles act as quick filters
    document.querySelectorAll(".stat").forEach((el) => el.addEventListener("click", () => {
      const { status, score } = el.dataset;
      state.status = status; $("#status").value = status;
      state.minScore = +(score || 0); $("#score").value = String(state.minScore);
      render();
    }));
  }

  // ---------- load ----------
  async function load() {
    // ?data=samples/qa.sample.json previews another file from this site
    const param = new URLSearchParams(location.search).get("data");
    const src = param && /^[\w./-]+\.json$/.test(param) && !param.includes("..") ? param : `data/${role}.json`;
    try {
      const res = await fetch(src, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.data = await res.json();
      if (!Array.isArray(state.data.jobs)) throw new Error("file has no jobs list");
    } catch (err) {
      listEl.innerHTML = location.protocol === "file:"
        ? `<div class="notice">Browsers block reading <code>${esc(src)}</code> from a page opened as a file.<br>Run <code>python3 -m http.server</code> in the project folder and open <code>http://localhost:8000/${esc(role)}.html</code>.</div>`
        : `<div class="notice">Could not load <code>${esc(src)}</code>: ${esc(err.message)}</div>`;
      return;
    }
    renderHeader();
    render();
  }

  bind();
  load();
  // Refresh expiry even when a page stays open across a deadline.
  setInterval(() => {
    if (state.data) { renderHeader(); render(); }
  }, 60_000);
})();
