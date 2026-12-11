"""Turn a source (careers page, job board, feed) into a list of job posts.

Each post is a dict: title, company, url, location, posted_date, description, source, work_mode.
Public APIs are preferred over scraping HTML: Greenhouse, Ashby, Lever, Workable, Workday,
Remotive, Remote OK, We Work Remotely, Himalayas.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from html.parser import HTMLParser
from xml.etree import ElementTree

from .common import fetch, plain, to_date


def post(title, company, url, source, location=None, posted=None, description="", work_mode=None, extra=None):
    p = {
        "title": plain(title, 200),
        "company": plain(company, 120) or "Unknown",
        "url": url,
        "source": source,
        "location": plain(location, 200) or None,
        "posted_date": to_date(posted),
        "description": plain(description, 4000),
        "work_mode": work_mode,
    }
    if extra:
        p.update(extra)
    return p


# ---------- ATS APIs ----------
def greenhouse(token: str, company: str, source: str):
    r = fetch(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true")
    if not r.ok:
        raise RuntimeError(f"greenhouse {token}: {r.error or r.status}")
    out = []
    for j in r.json().get("jobs", []):
        loc = (j.get("location") or {}).get("name")
        out.append(post(j.get("title"), company, j.get("absolute_url"), source, loc,
                        j.get("first_published") or j.get("updated_at"), j.get("content", ""),
                        "remote" if loc and "remote" in loc.lower() else None))
    return out


def ashby(name: str, company: str, source: str):
    r = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true")
    if not r.ok:
        raise RuntimeError(f"ashby {name}: {r.error or r.status}")
    out = []
    for j in r.json().get("jobs", []):
        if j.get("isListed") is False:
            continue
        wt = (j.get("workplaceType") or "").lower()
        mode = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get(wt) or ("remote" if j.get("isRemote") else None)
        comp = (j.get("compensation") or {}).get("compensationTierSummary")
        p = post(j.get("title"), company, j.get("jobUrl"), source, j.get("location"), j.get("publishedAt"),
                 j.get("descriptionPlain") or j.get("descriptionHtml", ""), mode)
        p["employment_type"] = j.get("employmentType")
        p["salary"] = comp
        out.append(p)
    return out


def lever(name: str, company: str, source: str):
    r = fetch(f"https://api.lever.co/v0/postings/{name}?mode=json")
    if not r.ok:
        raise RuntimeError(f"lever {name}: {r.error or r.status}")
    out = []
    for j in r.json():
        cat = j.get("categories") or {}
        mode = {"remote": "remote", "hybrid": "hybrid", "on-site": "onsite", "onsite": "onsite"}.get((j.get("workplaceType") or "").lower())
        p = post(j.get("text"), company, j.get("hostedUrl"), source, cat.get("location"), j.get("createdAt"),
                 j.get("descriptionPlain", ""), mode)
        p["employment_type"] = cat.get("commitment")
        out.append(p)
    return out


def workable(name: str, company: str, source: str):
    r = fetch(f"https://apply.workable.com/api/v1/widget/accounts/{name}")
    if not r.ok:
        raise RuntimeError(f"workable {name}: {r.error or r.status}")
    out = []
    for j in r.json().get("jobs", []):
        loc = ", ".join(x for x in (j.get("city"), j.get("country")) if x)
        out.append(post(j.get("title"), company, j.get("url") or j.get("shortlink"), source, loc,
                        j.get("published_on") or j.get("created_at"), "",
                        "remote" if j.get("telecommuting") else None))
    return out


def workday(url: str, company: str, source: str):
    """Workday career sites expose a JSON search endpoint."""
    p = urllib.parse.urlsplit(url)
    seg = [s for s in p.path.split("/") if s]
    if "myworkdaysite.com" in p.netloc:          # /en-US/recruiting/<tenant>/<site>
        i = seg.index("recruiting") if "recruiting" in seg else 0
        tenant, site = seg[i + 1], seg[i + 2]
        base = f"https://{p.netloc}/en-US/recruiting/{tenant}/{site}"
    else:                                         # <tenant>.wdN.myworkdayjobs.com/<site>
        tenant = p.netloc.split(".")[0]
        site = [s for s in seg if not re.match(r"^[a-z]{2}-[A-Z]{2}$", s)][0]
        base = f"https://{p.netloc}/{site}"
    api = f"https://{p.netloc}/wday/cxs/{tenant}/{site}/jobs"
    out, seen = [], set()
    for term in ("php", "qa", "quality", "test"):
        body = json.dumps({"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": term}).encode()
        r = fetch(api, data=body, headers={"Content-Type": "application/json", "Accept": "application/json"})
        if not r.ok:
            raise RuntimeError(f"workday {tenant}: {r.error or r.status}")
        for j in r.json().get("jobPostings", []):
            path = j.get("externalPath")
            if not path or path in seen:
                continue
            seen.add(path)
            out.append(post(j.get("title"), company, base + path, source, j.get("locationsText"), None, ""))
    return out


# ---------- job boards ----------
def remotive(source="remotive"):
    out = []
    for cat in ("software-dev", "qa"):
        r = fetch(f"https://remotive.com/api/remote-jobs?category={cat}&limit=200")
        if not r.ok:
            continue
        for j in r.json().get("jobs", []):
            p = post(j.get("title"), j.get("company_name"), j.get("url"), source, j.get("candidate_required_location"),
                     j.get("publication_date"), j.get("description", ""), "remote")
            p["salary"] = j.get("salary") or None
            p["employment_type"] = (j.get("job_type") or "").replace("_", " ").title() or None
            out.append(p)
    return out


def remoteok(source="remoteok"):
    r = fetch("https://remoteok.com/api")
    if not r.ok:
        raise RuntimeError(f"remoteok: {r.error or r.status}")
    out = []
    for j in r.json():
        if not isinstance(j, dict) or not j.get("position"):
            continue
        p = post(j.get("position"), j.get("company"), j.get("url") or j.get("apply_url"), source, j.get("location"),
                 j.get("epoch") or j.get("date"), j.get("description", ""), "remote")
        lo, hi = j.get("salary_min"), j.get("salary_max")
        p["salary"] = f"${lo:,}–{hi:,} / year" if lo and hi else None
        out.append(p)
    return out


def weworkremotely(source="weworkremotely"):
    out = []
    for feed in ("remote-back-end-programming-jobs", "remote-full-stack-programming-jobs", "remote-programming-jobs"):
        r = fetch(f"https://weworkremotely.com/categories/{feed}.rss")
        if not r.ok:
            continue
        root = ElementTree.fromstring(r.body)
        for it in root.iter("item"):
            title = it.findtext("title") or ""
            company, _, role = title.partition(": ")
            out.append(post(role or title, company if role else "Unknown", it.findtext("link"), source,
                            it.findtext("region"), it.findtext("pubDate"), it.findtext("description") or "", "remote"))
    return out


def himalayas(source="himalayas"):
    out = []
    for offset in (0, 20, 40, 60, 80):
        r = fetch(f"https://himalayas.app/jobs/api?limit=20&offset={offset}")
        if not r.ok:
            break
        jobs = r.json().get("jobs", [])
        for j in jobs:
            loc = ", ".join(j.get("locationRestrictions") or []) or "Worldwide"
            p = post(j.get("title"), j.get("companyName"), j.get("applicationLink") or j.get("guid"), source, loc,
                     j.get("pubDate"), j.get("description") or j.get("excerpt", ""), "remote")
            lo, hi, cur = j.get("minSalary"), j.get("maxSalary"), j.get("currency") or "USD"
            p["salary"] = f"{lo:,}–{hi:,} {cur} / year" if lo and hi else None
            p["employment_type"] = j.get("employmentType")
            out.append(p)
        if len(jobs) < 20:
            break
    return out


FEEDS = {"remotive": remotive, "remoteok": remoteok, "weworkremotely": weworkremotely, "himalayas": himalayas}
FEED_HOSTS = {"remotive.com": "remotive", "remoteok.com": "remoteok", "weworkremotely.com": "weworkremotely",
              "himalayas.app": "himalayas"}


# ---------- detection on a careers page ----------
GH_RES = [re.compile(r"greenhouse\.io/embed/job_board(?:/js)?\?for=([\w-]+)"),
          re.compile(r"boards-api\.greenhouse\.io/v1/boards/([\w-]+)"),
          re.compile(r"(?:job-)?boards(?:\.eu)?\.greenhouse\.io/(?!embed\b)([\w-]+)")]
ASHBY_RES = [re.compile(r"jobs\.ashbyhq\.com/(?!api\b)([\w.%-]+)"),
             re.compile(r"api\.ashbyhq\.com/posting-api/job-board/([\w.%-]+)")]
LEVER_RE = re.compile(r"jobs\.(?:eu\.)?lever\.co/([\w-]+)")
WORKABLE_RE = re.compile(r"apply\.workable\.com/(?!api\b|j\b)([\w-]+)")
WORKDAY_RE = re.compile(r"myworkday(?:jobs|site)\.com")


def detect_ats(url: str, page_html: str = "") -> tuple[str, str] | None:
    """Return (ats, token) if the URL or the page points at a known hiring system."""
    for text in (url, page_html):
        if not text:
            continue
        if WORKDAY_RE.search(urllib.parse.urlsplit(url).netloc) and text is url:
            return "workday", url
        for rx in GH_RES:
            m = rx.search(text)
            if m:
                return "greenhouse", m.group(1)
        for rx in ASHBY_RES:
            m = rx.search(text)
            if m:
                return "ashby", urllib.parse.unquote(m.group(1)).split("?")[0]
        m = LEVER_RE.search(text)
        if m:
            return "lever", m.group(1)
        m = WORKABLE_RE.search(text)
        if m:
            return "workable", m.group(1)
    return None


def run_ats(ats: str, token: str, company: str, source: str):
    return {"greenhouse": greenhouse, "ashby": ashby, "lever": lever, "workable": workable,
            "workday": workday}[ats](token, company, source)


# ---------- generic fallback: job-looking links on the page ----------
class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None


def generic_links(page_url: str, page_html: str, company: str, source: str, title_words: list[str]):
    parser = _Links()
    try:
        parser.feed(page_html)
    except Exception:
        return []
    out, seen = [], set()
    for href, text in parser.links:
        if not href or not text or not (4 <= len(text) <= 120):
            continue
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        low = text.lower()
        if not any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low) for w in title_words):
            continue
        url = urllib.parse.urljoin(page_url, href)
        if url.split("#")[0].rstrip("/") == page_url.split("#")[0].rstrip("/") or url in seen:
            continue
        seen.add(url)
        out.append(post(text, company, url, source))
    return out
