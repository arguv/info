"""Step 1 of a run: gather posts, skip known ones, pre-filter, and hand new posts to the AI.

Reads:  config/sources.yaml, requirements/*.md, data/*.json
Writes: work/collect.json (input for the AI and for `merge`), data/sources.json (link check)
It never changes the job files; `merge` does that.
"""
from __future__ import annotations

import datetime as dt
import difflib
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

from . import extractors as ex
from .common import (DATA, ROLES, ROOT, WORK, canonical_url, fetch, fingerprint, load_json, load_requirements,
                     load_yaml, norm_company, norm_title, now_iso, parse_iso, plain, save_json, today, url_key,
                     word_in)

# Locations that are clearly outside Armenia and the accepted region
FAR_LOCATION = re.compile(
    r"united states|\busa?\b|us only|u\.s\.|america|canada|ontario|toronto|vancouver|mexico|brazil|latam|latin|"
    r"australia|new zealand|apac|asia only|\basia\b|singapore|japan|korea|china|india|philippines|indonesia|"
    r"vietnam|malaysia|pakistan|africa|nigeria|kenya|argentina|colombia|chile|peru|"
    r",\s*(al|ak|az|ar|ca|co|ct|de|fl|ga|hi|id|il|in|ia|ks|ky|la|me|md|ma|mi|mn|ms|mo|mt|ne|nv|nh|nj|nm|ny|nc|nd|oh|ok|"
    r"or|pa|ri|sc|sd|tn|tx|ut|vt|va|wa|wv|wi|wy)\b|"
    r"^(al|ak|az|ar|ca|co|ct|de|fl|ga|hi|id|il|in|ia|ks|ky|la|me|md|ma|mi|mn|ms|mo|mt|ne|nv|nh|nj|nm|ny|nc|nd|oh|ok|"
    r"or|pa|ri|sc|sd|tn|tx|ut|vt|va|wa|wv|wi|wy)\s*-|ohio|wisconsin|minnesota|texas|california|new york")
# Link texts on job boards that are categories, not jobs ("Remote QA Jobs", "testing")
JUNK_TITLE = re.compile(r"\bjobs?\b\s*$|^remote .* jobs|^[a-z-]+$|jobs in |view all|see all|all jobs|^\+\d+|"
                        r"(developers|engineers|programming|testers)\s*$|^quality assurance$|\d[\d,]{2,}\s*$|^qa services$")

LINK_RE = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)


# ---------- careers list ----------
SECTION_RE = re.compile(r'<tr[^>]*class="[^"]*section-row[^"]*"[^>]*>\s*<th[^>]*>(.*?)</th>', re.I | re.S)


def sites_section(page: str) -> str:
    """Only the links under the "Sites" heading of the careers list; the "Ignore" section is skipped."""
    heads = list(SECTION_RE.finditer(page))
    for i, m in enumerate(heads):
        if plain(m.group(1)).strip().lower() == "sites":
            end = heads[i + 1].start() if i + 1 < len(heads) else len(page)
            return page[m.end():end]
    print("WARNING: no 'Sites' section found on the careers list; reading the whole page", flush=True)
    return page


def read_list(list_url: str) -> list[dict]:
    r = fetch(list_url)
    if not r.ok:
        raise RuntimeError(f"Could not read the careers list {list_url}: {r.error or r.status}")
    out, seen = [], set()
    for href, name in LINK_RE.findall(sites_section(r.text())):
        href = plain(href)
        if not href.startswith("http"):
            continue
        key = canonical_url(href)
        if key in seen:
            continue
        seen.add(key)
        out.append({"name": plain(name) or urllib.parse.urlsplit(href).netloc, "url": href})
    return out


def skip_reason(url: str, skip: dict) -> str | None:
    p = urllib.parse.urlsplit(url.lower())
    host = p.netloc.removeprefix("www.")
    for reason, rules in (skip or {}).items():
        for rule in rules or []:
            rhost, _, rpath = rule.lower().partition("/")
            if (host == rhost or host.endswith("." + rhost)) and p.path.lstrip("/").startswith(rpath):
                return reason
    return None


# ---------- pre-filter (cheap, deterministic) ----------
class Prefilter:
    def __init__(self, role: str, req: dict):
        self.role = role
        self.title_kw = [w.lower() for w in req.get("title_keywords", [])]
        self.exclude = [w.lower() for w in req.get("exclude_keywords", []) or []]
        self.reject_levels = [w.lower() for w in (req.get("seniority") or {}).get("reject", [])]
        self.must_any = [w.lower() for w in (req.get("skills") or {}).get("must_have_any", [])]
        self.denied = [c.lower() for c in (req.get("location") or {}).get("denied_countries", [])]

    def check(self, p: dict) -> tuple[bool, str]:
        title = p["title"].lower()
        if JUNK_TITLE.search(title):
            return False, "not a job (category link)"
        if not any(word_in(w, title) for w in self.title_kw):
            return False, "title not relevant"
        for w in self.exclude:
            if word_in(w, title):
                return False, f"excluded keyword: {w}"
        for w in self.reject_levels:
            if word_in(w, title):
                return False, f"level: {w}"
        loc = (p.get("location") or "").lower()
        open_loc = re.search(r"worldwide|anywhere|global|armenia|yerevan|europe|emea|cis\b|caucasus|georgia|middle east|central asia", loc)
        for c in self.denied:
            if word_in(c, loc) and not open_loc:
                return False, f"denied country: {c}"
        if loc and not open_loc and FAR_LOCATION.search(loc):
            return False, f"location outside the region: {p['location']}"
        if not loc and FAR_LOCATION.search(title) and not re.search(r"worldwide|anywhere|europe|emea|armenia", title):
            return False, "location in the title is outside the region"
        desc = p.get("description") or ""
        if self.role == "dev":
            # With a description, PHP must appear somewhere; without one, it must be in the title
            text = (title + " " + desc).lower() if len(desc) > 300 else title
            if not any(word_in(w, text) for w in self.must_any):
                return False, "no PHP/Symfony/Laravel/Drupal in the post"
        return True, ""


# ---------- per-source work ----------
def process_source(src: dict, title_words: list[str]) -> dict:
    """Link-check one list entry and pull posts from it."""
    res = {"name": src["name"], "url": src["url"], "skip": src.get("skip"), "posts": [], "method": None, "error": None}
    r = fetch(src["url"])
    res["http_status"], res["final_url"] = r.status, r.final_url
    if r.ok:
        res["status"] = "redirect" if r.final_url and canonical_url(r.final_url) != canonical_url(src["url"]) else "ok"
    elif r.status in (401, 403, 429, 503):
        res["status"] = "blocked"
    elif r.status in (404, 410):
        res["status"] = "dead"
    else:
        res["status"] = "error"
    res["error"] = r.error
    if src.get("skip"):
        return res

    host = urllib.parse.urlsplit(src["url"]).netloc.lower().removeprefix("www.")
    if host in ex.FEED_HOSTS:
        res["method"] = f"feed:{ex.FEED_HOSTS[host]}"          # handled once, in run_feeds
        return res
    page = r.text() if r.ok and "html" in (r.content_type or "html") else ""
    ats = ex.detect_ats(src["url"], page)
    if ats:
        try:
            res["posts"] = ex.run_ats(ats[0], ats[1], src["name"], src["name"])
            res["method"] = f"{ats[0]}:{ats[1]}" if ats[0] != "workday" else "workday"
            return res
        except Exception as e:  # fall back to the page itself
            res["error"] = str(e)[:200]
    if page:
        res["posts"] = ex.generic_links(r.final_url or src["url"], page, src["name"], src["name"], title_words)
        res["method"] = "page links"
    return res


def run_feeds(names) -> tuple[list[dict], list[dict]]:
    posts, errors = [], []
    for n in names:
        try:
            got = ex.FEEDS[n]()
            posts += got
        except Exception as e:
            errors.append({"source": n, "message": str(e)[:200]})
    return posts, errors


# ---------- main ----------
def main(limit_sources: int | None = None) -> None:
    run_at = now_iso()
    cfg = load_yaml(ROOT / "config" / "sources.yaml")
    reqs = {r: load_requirements(r) for r in ROLES}
    filters = {r: Prefilter(r, reqs[r][0]) for r in ROLES}
    title_words = sorted({w for r in ROLES for w in filters[r].title_kw})

    data = {r: load_json(DATA / f"{r}.json") for r in ROLES}
    seen = load_json(DATA / "seen-index.json")
    old_sources = {s["url"]: s for s in (load_json(DATA / "sources.json", {}) or {}).get("sources", [])}

    # Cut-off date: posts published before it are ignored
    lasts = [d["last_search_at"] for d in data.values() if d.get("last_search_at")]
    if lasts:
        cutoff = (min(parse_iso(x) for x in lasts) - dt.timedelta(days=1)).date()
    else:
        cutoff = today() - dt.timedelta(days=int(cfg.get("first_run_max_age_days", 14)))

    # 1. Sources: careers list + extra feeds
    # If the list can't be read (no network, blocked), carry on with an empty list so the
    # run can still do its own web search and merge; data/sources.json is then left as it was.
    list_error = None
    try:
        sources = read_list(cfg["list_url"])
    except Exception as e:  # noqa: BLE001
        list_error = f"careers list unreachable: {e}"
        sources = []
        print(f"WARNING: {list_error}. Continuing without it.", flush=True)
    if limit_sources:
        sources = sources[:limit_sources]
    for s in sources:
        s["skip"] = skip_reason(s["url"], cfg.get("skip"))
    print(f"careers list: {len(sources)} links ({sum(1 for s in sources if s['skip'])} skipped)")

    done = [0]

    def work(s):
        r = process_source(s, title_words)
        done[0] += 1
        print(f"  [{done[0]}/{len(sources)}] {r['status']:<8} {len(r['posts']):>4} posts  {s['name']}", flush=True)
        return r

    with ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(work, sources))
    print("reading job feeds…", flush=True)
    feed_names = sorted(set(cfg.get("extra_feeds", [])) |
                        {r["method"].split(":")[1] for r in results if (r["method"] or "").startswith("feed:")})
    feed_posts, errors = run_feeds(feed_names)

    if list_error:
        errors.insert(0, {"source": "careers list", "message": list_error})
    all_posts = [p for r in results for p in r["posts"]] + feed_posts
    errors += [{"source": r["name"], "message": r["error"]} for r in results
               if r["error"] and not r["skip"] and r["status"] in ("error", "dead")]

    # 2. Index what we already know
    jobs_by_url, jobs_by_fp, jobs_by_company = {}, {}, {}
    for role, d in data.items():
        for j in d["jobs"]:
            for u in j["urls"]:
                jobs_by_url.setdefault(canonical_url(u), []).append((role, j))
            jobs_by_fp.setdefault(j["fingerprint"], []).append((role, j))
            jobs_by_company.setdefault(norm_company(j["company"]), []).append((role, j))

    seen_again, aliases, candidates, prefiltered = {}, [], [], {r: 0 for r in ROLES}
    posts_per_source, matched_per_source = {}, {}
    done_keys = set()
    for p in all_posts:
        if not p.get("url") or not p.get("title"):
            continue
        cu = canonical_url(p["url"])
        key = url_key(cu)
        if key in done_keys:
            continue
        done_keys.add(key)
        posts_per_source[p["source"]] = posts_per_source.get(p["source"], 0) + 1
        fp = fingerprint(p["company"], p["title"])

        # Already stored job? (same URL or same fingerprint)
        known = jobs_by_url.get(cu) or jobs_by_fp.get(fp)
        known_roles = {role for role, _job in known or []}
        if known:
            for role, j in known:
                seen_again.setdefault(role, set()).add(j["id"])
                if cu not in [canonical_url(u) for u in j["urls"]]:
                    aliases.append({"role": role, "job_id": j["id"], "url": cu, "source": p["source"]})
            matched_per_source[p["source"]] = matched_per_source.get(p["source"], 0) + 1

        # Too old?
        if not known and p.get("posted_date") and p["posted_date"] < cutoff.isoformat():
            continue

        # Already judged by the AI under the current requirements?
        entry = (seen.get("entries") or {}).get(key)
        roles_needed = []
        for role in ROLES:
            if role in known_roles:
                continue
            dec = (entry or {}).get("decisions", {}).get(role)
            if dec and dec.get("result") == "rejected" and dec.get("requirements_hash") == reqs[role][1]:
                continue
            if dec and dec.get("result") == "matched":
                continue
            ok, _why = filters[role].check(p)
            if ok:
                roles_needed.append(role)
            else:
                prefiltered[role] += 1
        if not roles_needed:
            continue

        # Possible duplicate of a stored job (similar title, same company)?
        similar = []
        for role, j in jobs_by_company.get(norm_company(p["company"]), []):
            ratio = difflib.SequenceMatcher(None, norm_title(p["title"]), norm_title(j["title"])).ratio()
            if ratio >= 0.9 and (dt.datetime.now(parse_iso(j["last_seen_at"]).tzinfo) - parse_iso(j["last_seen_at"])).days <= 45:
                seen_again.setdefault(role, set()).add(j["id"])
                aliases.append({"role": role, "job_id": j["id"], "url": cu, "source": p["source"]})
                roles_needed = [r for r in roles_needed if r != role]
            elif ratio >= 0.75:
                similar.append({"role": role, "job_id": j["id"], "title": j["title"], "company": j["company"]})
        if not roles_needed:
            continue

        candidates.append({
            "key": key, "url": cu, "original_url": p["url"], "title": p["title"], "company": p["company"],
            "fingerprint": fp, "source": p["source"], "location": p.get("location"), "work_mode": p.get("work_mode"),
            "posted_date": p.get("posted_date"), "salary": p.get("salary"), "employment_type": p.get("employment_type"),
            "roles": roles_needed, "description": (p.get("description") or "")[:1500],
            "possible_duplicates": similar,
        })

    # Newest first; cap how many go to the AI this run
    candidates.sort(key=lambda c: c["posted_date"] or "0000", reverse=True)
    cap = int(cfg.get("max_candidates_per_run", 80))
    deferred = max(0, len(candidates) - cap)
    candidates = candidates[:cap]

    # 3. Check links of stored open jobs (dead link -> expired in merge)
    open_jobs = {}
    for role, d in data.items():
        for j in d["jobs"]:
            if j["status"] != "expired" and j["id"] not in seen_again.get(role, set()):
                link = j["links"].get("official") or j["links"].get("secondary")
                if link:
                    open_jobs.setdefault(link, []).append((role, j["id"]))
    with ThreadPoolExecutor(max_workers=16) as pool:
        checks = dict(zip(open_jobs, pool.map(fetch, open_jobs)))
    dead = [{"role": role, "job_id": jid} for link, r in checks.items() if r.status in (404, 410)
            for role, jid in open_jobs[link]]

    # 4. Career pages for the AI to open (no feed found, page loads), rotating by last visit
    browse_pool = [r for r in results if not r["skip"] and r["status"] in ("ok", "redirect")
                   and not r["posts"] and r["method"] in ("page links", None)]
    browse_pool.sort(key=lambda r: (old_sources.get(r["url"], {}).get("last_browsed_at") or ""))
    to_browse = [{"name": r["name"], "url": r["url"]} for r in browse_pool[: int(cfg.get("browse_per_run", 8))]]

    # 5. Save
    save_json(WORK / "collect.json", {
        "run_at": run_at,
        "cutoff_date": cutoff.isoformat(),
        "requirements_hash": {r: reqs[r][1] for r in ROLES},
        "sources_checked": sorted({r["name"] for r in results if not r["skip"]} | set(feed_names)),
        "found": len(done_keys),
        "prefiltered_out": prefiltered,
        "deferred_to_next_run": deferred,
        "errors": errors,
        "seen_again": {r: sorted(v) for r, v in seen_again.items()},
        "aliases": aliases,
        "dead_job_links": dead,
        "browse": to_browse,
        "candidates": candidates,
    })
    if not list_error:
        save_json(DATA / "sources.json", {
            "checked_at": run_at,
            "sources": [{
                "name": r["name"], "url": r["url"], "status": r["status"], "http_status": r["http_status"],
                "final_url": r["final_url"] if r["status"] == "redirect" else None,
                "skipped": r["skip"], "method": r["method"],
                "posts_found": len(r["posts"]) if not (r["method"] or "").startswith("feed:") else None,
                "last_browsed_at": old_sources.get(r["url"], {}).get("last_browsed_at"),
                "matched_jobs": old_sources.get(r["url"], {}).get("matched_jobs", 0),
            } for r in results],
        })

    print(f"posts found: {len(done_keys)} | already stored: {sum(len(v) for v in seen_again.values())} "
          f"| new for the AI: {len(candidates)} (+{deferred} deferred) | pre-filtered out: {prefiltered} "
          f"| dead job links: {len(dead)} | pages to browse: {len(to_browse)} | source errors: {len(errors)}")
    print(f"wrote {WORK / 'collect.json'}")
