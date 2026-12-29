// Run with: node --test tests/jobs.test.cjs
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { test } = require("node:test");
const vm = require("node:vm");
const script = readFileSync(require("node:path").join(__dirname, "../assets/jobs.js"), "utf8");

function job(title, fields = {}) {
  return {
    title, company: "Example", status: "active", score: 90,
    found_at: "2026-12-28T18:00:00+04:00", last_seen_at: "2026-12-28T18:00:00+04:00",
    links: { official: "https://example.com/job" }, ...fields,
  };
}

async function page(jobs, time = "2026-12-29T12:00:00Z") {
  let now = Date.parse(time), refresh;
  class Clock extends Date {
    constructor(...args) { super(...(args.length ? args : [now])); }
    static now() { return now; }
  }
  const elements = new Map();
  function element(selector) {
    if (!elements.has(selector)) elements.set(selector, {
      textContent: "", innerHTML: "", value: "", handlers: {},
      addEventListener(event, handler) { this.handlers[event] = handler; },
    });
    return elements.get(selector);
  }
  vm.runInNewContext(script, {
    Date: Clock, Intl, URL, URLSearchParams,
    location: { search: "", protocol: "https:" },
    document: { body: { dataset: { role: "qa" } }, querySelector: element, querySelectorAll: () => [] },
    fetch: async () => ({ ok: true, json: async () => ({ jobs, last_search_at: "2026-12-26T18:00:00+04:00" }) }),
    setInterval(callback) { refresh = callback; },
  });
  await new Promise(setImmediate);
  return {
    element,
    filter(status) { element("#status").handlers.change({ target: { value: status } }); },
    advance(time) { now = Date.parse(time); refresh(); },
  };
}

test("expired deadlines and stale jobs agree across cards, counters, and filters", async () => {
  const p = await page([
    job("Deadline passed", { status: "new", deadline_date: "2026-12-28" }),
    job("Stale listing", { last_seen_at: "2026-12-15T12:00:00Z" }),
    job("Closes today", { status: "new", deadline_date: "2026-12-29" }),
    job("Stored expired", { status: "expired" }),
    job("Current listing"),
  ]);
  assert.equal(p.element("#n-open").textContent, 2);
  assert.equal(p.element("#n-new").textContent, 1);
  assert.equal(p.element("#n-top").textContent, 2);
  assert.equal(p.element("#n-soon").textContent, 1);
  assert.doesNotMatch(p.element("#list").innerHTML, /Deadline passed|Stale listing|Stored expired/);
  p.filter("expired");
  assert.equal(p.element("#count").textContent, "3 jobs shown");
  assert.match(p.element("#list").innerHTML, /Deadline passed/);
  assert.match(p.element("#list").innerHTML, /badge expired/);
  assert.doesNotMatch(p.element("#list").innerHTML, /badge new/);
  p.filter("new");
  assert.equal(p.element("#count").textContent, "1 job shown");
  p.filter("all");
  assert.equal(p.element("#count").textContent, "5 jobs shown");
});

test("an open page expires deadlines at Yerevan midnight", async () => {
  const p = await page([job("Deadline boundary", { deadline_date: "2026-12-29" })], "2026-12-29T19:59:00Z");
  assert.equal(p.element("#n-open").textContent, 1);
  p.advance("2026-12-29T20:00:00Z");
  assert.equal(p.element("#n-open").textContent, 0);
  p.filter("expired");
  assert.match(p.element("#list").innerHTML, /Deadline boundary/);
});

test("the unseen cutoff uses fourteen elapsed days", async () => {
  const p = await page([job("Age boundary", { last_seen_at: "2026-12-15T12:00:01Z" })]);
  assert.equal(p.element("#n-open").textContent, 1);
  p.advance("2026-12-29T12:00:01Z");
  assert.equal(p.element("#n-open").textContent, 0);
});
