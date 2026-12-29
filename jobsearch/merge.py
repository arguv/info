"""Step 3 of a run: apply the AI's decisions to the job files, with no duplicates.

Reads:  work/collect.json, work/decisions.json
Writes: data/dev.json, data/qa.json, data/seen-index.json, data/sources.json
Rules:  rules/job-data-rules.md, sections 5 and 6.
"""
from __future__ import annotations

import datetime as dt
import difflib
import shutil
import sys
import urllib.parse

from .common import (DATA, ROLES, ROOT, WORK, canonical_url, fingerprint, load_json, load_requirements,
                     norm_company, norm_title,
                     parse_iso, save_json, today, url_key)

OFFICIAL_HOSTS = ("greenhouse.io", "lever.co", "ashbyhq.com", "workable.com", "myworkdayjobs.com",
                  "myworkdaysite.com", "peopleforce", "factorial.com", "bamboohr.com", "recruitee.com",
                  "smartrecruiters.com", "teamtailor.com", "personio")
BOARD_HOSTS = ("linkedin.com", "staff.am", "job.am", "hr.am", "t.me", "remotive.com", "remoteok.com",
               "weworkremotely.com", "himalayas.app", "indeed.", "glassdoor.", "wellfound.com", "djinni.co",
               "hh.ru", "careercenter.am", "jobs.workable.com", "remotebackendjobs.com", "remotehunter.com",
               "hirify.me", "hirehi.ru", "kake.co", "larajobs.com", "euremotejobs.com", "jooble", "dice.com", "builtin.com")
JOB_FIELDS = ["id", "fingerprint", "title", "company", "links", "urls", "posted_date", "deadline_date", "found_at",
              "last_seen_at", "source", "location", "work_mode", "employment_type", "salary", "score", "reasons",
              "missing", "status", "reopened_at"]


def is_board(url: str) -> bool:
    host = urllib.parse.urlsplit(url).netloc.lower()
    return any(b in host for b in BOARD_HOSTS) and not any(o in host for o in OFFICIAL_HOSTS)


def ordered(job: dict) -> dict:
    out = {k: job[k] for k in JOB_FIELDS if k in job}
    if out.get("reopened_at") is None:
        out.pop("reopened_at", None)
    return out


def add_url(job: dict, url: str) -> None:
    cu = canonical_url(url)
    if cu and cu not in job["urls"]:
        job["urls"].append(cu)
    if is_board(cu):
        if not job["links"]["secondary"]:
            job["links"]["secondary"] = cu
    elif not job["links"]["official"]:
        job["links"]["official"] = cu


def fill(job: dict, field: str, value) -> None:
    if value not in (None, "", []) and job.get(field) in (None, "", []):
        job[field] = value


def deduplicate(jobs: list[dict]) -> tuple[list[dict], dict[str, str]]:
    """Merge connected duplicate groups, preserving the earliest job's identity."""
    jobs = sorted(jobs, key=lambda j: j["found_at"])
    parents = list(range(len(jobs)))
    owners = {}

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for i, job in enumerate(jobs):
        keys = [("id", job["id"]), ("fp", job["fingerprint"])]
        keys += [("url", canonical_url(u)) for u in job["urls"]]
        for key in keys:
            if key in owners:
                a, b = root(i), root(owners[key])
                parents[max(a, b)] = min(a, b)
            else:
                owners[key] = i

    kept, redirects = {}, {}
    for i, job in enumerate(jobs):
        group = root(i)
        if group not in kept:
            kept[group] = job
            continue
        other = kept[group]
        if job["id"] != other["id"]:
            redirects[job["id"]] = other["id"]
        for kind in ("official", "secondary"):
            fill(other["links"], kind, job["links"].get(kind))
        for u in job["urls"]:
            add_url(other, u)
        for field in ("deadline_date", "location", "work_mode", "employment_type", "salary",
                      "score", "reasons", "missing", "reopened_at"):
            fill(other, field, job.get(field))
        if job.get("posted_date"):
            other["posted_date"] = min(other.get("posted_date") or job["posted_date"], job["posted_date"])
        other["last_seen_at"] = max(other["last_seen_at"], job["last_seen_at"])
        if other["status"] == "expired" and job["status"] != "expired":
            other["status"] = "active"
    return list(kept.values()), redirects


class RoleFile:
    def __init__(self, role: str):
        self.role = role
        self.path = DATA / f"{role}.json"
        self.data = load_json(self.path)
        self.by_id = {j["id"]: j for j in self.data["jobs"]}
        self.new_count = 0
        self.new_ids = set()

    def find(self, url: str, fp: str, company: str, title: str, same_as: str | None):
        if same_as and same_as in self.by_id:
            return self.by_id[same_as]
        cu = canonical_url(url)
        for j in self.data["jobs"]:
            if cu in j["urls"] or j["fingerprint"] == fp:
                return j
        nc, nt = norm_company(company), norm_title(title)
        for j in self.data["jobs"]:
            if norm_company(j["company"]) == nc and difflib.SequenceMatcher(None, nt, norm_title(j["title"])).ratio() >= 0.9:
                if (dt.datetime.now(dt.timezone.utc) - parse_iso(j["last_seen_at"])).days <= 45:
                    return j
        return None

    def touch(self, job: dict, run_at: str) -> None:
        job["last_seen_at"] = run_at
        if job["status"] == "expired":
            if job.get("deadline_date") and job["deadline_date"] < today().isoformat():
                return  # deadline passed: stays expired
            job["status"] = "active"
            job["reopened_at"] = run_at


def main() -> None:
    collect = load_json(WORK / "collect.json")
    decisions = load_json(WORK / "decisions.json")
    if not collect:
        sys.exit("work/collect.json is missing: run `python -m jobsearch collect` first.")
    if not decisions:
        sys.exit("work/decisions.json is missing: the AI step writes it (see RUN.md).")
    if decisions.get("run_at") != collect["run_at"]:
        sys.exit("work/decisions.json belongs to a different run than work/collect.json.")

    run_at = collect["run_at"]
    files = {r: RoleFile(r) for r in ROLES}
    seen = load_json(DATA / "seen-index.json")
    entries = seen.setdefault("entries", {})
    cands = {c["url"]: c for c in collect["candidates"]}
    errors = list(collect.get("errors", []))
    matched_count = {r: 0 for r in ROLES}
    thresholds = {r: int((load_requirements(r)[0].get('scoring') or {}).get('threshold', 60)) for r in ROLES}

    # A job is "new" only in the run that found it
    for f in files.values():
        for j in f.data["jobs"]:
            if j["status"] == "new":
                j["status"] = "active"

    # Stored jobs seen again by a source, and new links for them
    for role, ids in collect.get("seen_again", {}).items():
        for jid in ids:
            if jid in files[role].by_id:
                files[role].touch(files[role].by_id[jid], run_at)
    for a in collect.get("aliases", []):
        j = files[a["role"]].by_id.get(a["job_id"])
        if j:
            add_url(j, a["url"])

    # The AI's decisions
    for d in decisions.get("results", []):
        role = d.get("role")
        if role not in ROLES or d.get("decision") not in ("matched", "rejected") or not d.get("url"):
            errors.append({"source": "decisions", "message": f"skipped malformed decision: {str(d)[:120]}"})
            continue
        c = cands.get(canonical_url(d["url"]), {})
        title = d.get("title") or c.get("title")
        company = d.get("company") or c.get("company") or "Unknown"
        threshold = thresholds[role]
        score = d.get("score")
        result = d["decision"]
        if result == "matched" and isinstance(score, (int, float)) and score < threshold:
            result = "rejected"
        key = url_key(d["url"])
        fp = fingerprint(company, title or d["url"])
        entry = entries.setdefault(key, {"url": canonical_url(d["url"]), "fingerprint": fp, "first_seen": run_at,
                                         "last_seen": run_at, "decisions": {}})
        entry["last_seen"] = run_at

        if result == "rejected" or not title:
            entry["decisions"][role] = {"result": "rejected", "requirements_hash": collect["requirements_hash"][role]}
            continue

        f = files[role]
        job = f.find(d["url"], fp, company, title, d.get("same_as"))
        if job is None:
            job = {
                "id": key, "fingerprint": fp, "title": title, "company": company,
                "links": {"official": None, "secondary": None}, "urls": [],
                "posted_date": None, "deadline_date": None, "found_at": run_at, "last_seen_at": run_at,
                "source": d.get("source") or c.get("source") or urllib.parse.urlsplit(d["url"]).netloc,
                "location": None, "work_mode": None, "employment_type": None, "salary": None,
                "score": None, "reasons": [], "missing": [], "status": "new",
            }
            f.data["jobs"].append(job)
            f.by_id[key] = job
            f.new_ids.add(key)
        else:
            f.touch(job, run_at)
        # Links the AI labelled win; only unlabelled links are classified by host
        if d.get("official_url"):
            job["links"]["official"] = canonical_url(d["official_url"])
        if d.get("secondary_url") and canonical_url(d["secondary_url"]) != job["links"]["official"]:
            job["links"]["secondary"] = job["links"]["secondary"] or canonical_url(d["secondary_url"])
        labelled = {canonical_url(u) for u in (d.get("official_url"), d.get("secondary_url")) if u}
        for u in (d.get("official_url"), d.get("url"), d.get("secondary_url"), c.get("original_url")):
            if not u:
                continue
            if canonical_url(u) in labelled or labelled:
                cu = canonical_url(u)
                if cu not in job["urls"]:
                    job["urls"].append(cu)
            else:
                add_url(job, u)
        for field in ("posted_date", "deadline_date", "location", "work_mode", "employment_type", "salary"):
            fill(job, field, d.get(field) or c.get(field))
        if d.get("posted_date") and job["posted_date"] and d["posted_date"] < job["posted_date"]:
            job["posted_date"] = d["posted_date"]
        if isinstance(score, (int, float)):
            job["score"] = int(score)
            job["reasons"] = d.get("reasons") or job["reasons"]
            job["missing"] = d.get("missing") or job["missing"]
        entry["decisions"][role] = {"result": "matched", "job_id": job["id"]}
        matched_count[role] += 1

    # Expiry: deadline passed, unseen for 14 days, or dead link
    dead = {(x["role"], x["job_id"]) for x in collect.get("dead_job_links", [])}
    now = parse_iso(run_at)
    for role, f in files.items():
        for j in f.data["jobs"]:
            if j["status"] == "expired":
                continue
            if (j.get("deadline_date") and j["deadline_date"] < today().isoformat()) \
                    or (now - parse_iso(j["last_seen_at"])).days >= 14 or (role, j["id"]) in dead:
                j["status"] = "expired"

    # Final duplicate check (rules 6.6)
    for role, f in files.items():
        kept, redirects = deduplicate(f.data["jobs"])
        for old_id, job_id in redirects.items():
            errors.append({"source": "dedupe", "message": f"merged duplicate {old_id[:8]} into {job_id[:8]}"})
        for entry in entries.values():
            decision = entry["decisions"].get(role, {})
            if decision.get("result") == "matched" and decision.get("job_id") in redirects:
                decision["job_id"] = redirects[decision["job_id"]]
        f.new_count = len(f.new_ids - redirects.keys())
        f.data["jobs"] = [ordered(j) for j in sorted(kept, key=lambda x: x["found_at"], reverse=True)]

    # Search log + timestamps
    for role, f in files.items():
        f.data["last_search_at"] = run_at
        f.data["searches"].insert(0, {
            "searched_at": run_at,
            "sources": collect["sources_checked"] + (["web search"] if decisions.get("web_search_done") else []),
            "found": collect["found"],
            "matched": matched_count[role],
            "new": f.new_count,
            **({"errors": errors[:50]} if errors else {}),
        })
        del f.data["searches"][60:]

    # Seen index upkeep
    seen["updated_at"] = run_at
    seen["requirements_hash"] = collect["requirements_hash"]
    for k in [k for k, e in entries.items()
              if all(dd["result"] == "rejected" for dd in e["decisions"].values())
              and (now - parse_iso(e["last_seen"])).days > 60]:
        del entries[k]

    # Sources page: browsed pages and matched-job counts
    src = load_json(DATA / "sources.json", {"sources": []})
    browsed = set(decisions.get("browsed_sources", []))
    counts = {}
    for f in files.values():
        for j in f.data["jobs"]:
            counts[j["source"]] = counts.get(j["source"], 0) + 1
    for s in src["sources"]:
        if s["name"] in browsed:
            s["last_browsed_at"] = run_at
        s["matched_jobs"] = counts.get(s["name"], 0)

    validate({r: f.data for r, f in files.items()}, seen)
    for f in files.values():
        save_json(f.path, f.data)
    save_json(DATA / "seen-index.json", seen)
    save_json(DATA / "sources.json", src)

    total_jobs = sum(len(f.data["jobs"]) for f in files.values())
    samples = ROOT / "samples"
    if total_jobs and samples.exists():
        shutil.rmtree(samples)
        print("real results exist: removed samples/")

    summary = ", ".join(f"{f.new_count} new {r}" for r, f in files.items())
    print(f"SUMMARY: {summary}")
    (WORK / "summary.txt").write_text(summary + "\n", encoding="utf-8")


def validate(job_files: dict, seen: dict) -> None:
    try:
        from jsonschema import Draft202012Validator as V
    except ImportError:
        print("note: jsonschema not installed, skipping schema check")
        return
    js = load_json(ROOT / "schema" / "jobs.schema.json")
    ss = load_json(ROOT / "schema" / "seen-index.schema.json")
    problems = []
    for role, d in job_files.items():
        problems += [f"{role}.json: {e.json_path}: {e.message}" for e in V(js, format_checker=V.FORMAT_CHECKER).iter_errors(d)]
    problems += [f"seen-index.json: {e.json_path}: {e.message}" for e in V(ss, format_checker=V.FORMAT_CHECKER).iter_errors(seen)]
    if problems:
        sys.exit("Schema check failed, nothing saved:\n" + "\n".join(problems[:20]))
