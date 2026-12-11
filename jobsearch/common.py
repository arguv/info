"""Shared helpers: paths, time, HTTP, canonical URLs, fingerprints, text cleanup.

Rules these implement: rules/job-data-rules.md (sections 4 and 6).
"""
from __future__ import annotations

import datetime as dt
import email.utils
import gzip
import hashlib
import html
import json
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WORK = ROOT / "work"
ROLES = ("dev", "qa")
TZ = dt.timezone(dt.timedelta(hours=4))  # Asia/Yerevan, no DST

# This machine's IPv6 route hangs, and Python tries each address in turn (curl falls back
# quickly). Try IPv4 addresses first.
_getaddrinfo = socket.getaddrinfo


def _ipv4_first(*args, **kwargs):
    return sorted(_getaddrinfo(*args, **kwargs), key=lambda a: a[0] != socket.AF_INET)


socket.getaddrinfo = _ipv4_first

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) job-search-tracker/1.0 (personal job search)"


# ---------- time ----------
def now_iso() -> str:
    return dt.datetime.now(TZ).replace(microsecond=0).isoformat()


def parse_iso(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def today() -> dt.date:
    return dt.datetime.now(TZ).date()


def to_date(value) -> str | None:
    """Best-effort conversion of an API date (ISO, RFC 822, unix s/ms) to YYYY-MM-DD in Yerevan time."""
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, (int, float)) or (isinstance(value, str) and value.isdigit()):
            n = float(value)
            if n > 1e12:
                n /= 1000
            return dt.datetime.fromtimestamp(n, TZ).date().isoformat()
        s = str(value).strip()
        if re.match(r"^\d{4}-\d{2}-\d{2}$", s):
            return s
        if re.match(r"^\d{4}-\d{2}-\d{2}[T ]", s):
            d = dt.datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T", 1))
            if d.tzinfo is None:
                d = d.replace(tzinfo=dt.timezone.utc)
            return d.astimezone(TZ).date().isoformat()
        d = email.utils.parsedate_to_datetime(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.astimezone(TZ).date().isoformat()
    except (ValueError, TypeError, OverflowError):
        return None


# ---------- files ----------
def load_json(path: Path, default=None):
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    tmp.replace(path)


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_requirements(role: str) -> tuple[dict, str]:
    """Return (YAML header, sha1 of the whole file)."""
    path = ROOT / "requirements" / f"{role}.md"
    text = path.read_text(encoding="utf-8")
    header = yaml.safe_load(text.split("---")[1])
    return header, sha1(text)


# ---------- hashing ----------
def sha1(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()


# ---------- HTTP ----------
class FetchResult:
    def __init__(self, url, status=None, final_url=None, body=b"", error=None, content_type=""):
        self.url, self.status, self.final_url, self.body, self.error = url, status, final_url, body, error
        self.content_type = content_type

    @property
    def ok(self) -> bool:
        return self.status is not None and 200 <= self.status < 400

    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.body.decode("utf-8", errors="replace"))


def fetch(url: str, *, timeout: float = 20, data: bytes | None = None, headers: dict | None = None,
          max_bytes: int = 8_000_000) -> FetchResult:
    h = {"User-Agent": USER_AGENT, "Accept": "*/*", "Accept-Encoding": "gzip, deflate", "Accept-Language": "en"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method="POST" if data else "GET")
    deadline = time.monotonic() + timeout * 2   # hard cap, even for servers that trickle data
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            chunks, size = [], 0
            while size < max_bytes:
                if time.monotonic() > deadline:
                    raise TimeoutError(f"download took longer than {timeout * 2:.0f}s")
                chunk = resp.read(65536)
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
            body = b"".join(chunks)
            enc = (resp.headers.get("Content-Encoding") or "").lower()
            if enc == "gzip":
                body = gzip.decompress(body)
            elif enc == "deflate":
                body = zlib.decompress(body)
            return FetchResult(url, resp.status, resp.geturl(), body, content_type=resp.headers.get("Content-Type", ""))
    except urllib.error.HTTPError as e:
        return FetchResult(url, e.code, e.geturl() if hasattr(e, "geturl") else url, b"", f"HTTP {e.code}")
    except Exception as e:  # DNS, TLS, timeout, decode…
        return FetchResult(url, None, None, b"", f"{type(e).__name__}: {e}"[:200])


# ---------- text ----------
TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def plain(s: str | None, limit: int | None = None) -> str:
    if not s:
        return ""
    s = html.unescape(TAG_RE.sub(" ", html.unescape(s)))
    s = WS_RE.sub(" ", s).strip()
    return s[:limit] if limit else s


# ---------- canonical URL (rules 6.1) ----------
TRACKING = {"ref", "refid", "trk", "trackingid", "src", "source", "gh_src", "lever-source", "fbclid", "gclid",
            "utm", "mc_cid", "mc_eid", "ref_src", "referrer"}
LANG_PREFIX_HOSTS = {"staff.am", "job.am", "hr.am"}


def canonical_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return url
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").lower()
    for pre in ("www.", "m.", "mobile."):
        if host.startswith(pre):
            host = host[len(pre):]
    path = p.path or "/"
    query = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True)
             if not (k.lower().startswith("utm_") or k.lower() in TRACKING)]
    q = dict(urllib.parse.parse_qsl(p.query))

    if host.endswith("linkedin.com"):
        m = re.search(r"/jobs/view/(?:[^/]*-)?(\d+)", path) or (re.match(r"(\d+)$", q.get("currentJobId", "")))
        if m:
            return f"https://linkedin.com/jobs/view/{m.group(1)}"
    if host in ("job-boards.greenhouse.io", "boards.greenhouse.io", "job-boards.eu.greenhouse.io"):
        host = "boards.greenhouse.io"
        seg = [s for s in path.split("/") if s]
        if "gh_jid" in q and seg:
            return f"https://boards.greenhouse.io/{seg[0]}/jobs/{q['gh_jid']}"
        query = []
    elif "gh_jid" in q:
        query = [(k, v) for k, v in query if k == "gh_jid"]
    if host == "jobs.lever.co":
        path = re.sub(r"/apply/?$", "", path)
        query = []
    if host in ("jobs.ashbyhq.com", "apply.workable.com"):
        path = re.sub(r"/(application|apply)/?$", "", path)
    if host in LANG_PREFIX_HOSTS:
        path = re.sub(r"^/(en|hy|ru|am)(?=/)", "", path)
    if host == "t.me":
        path = re.sub(r"^/s/", "/", path)
        query = []

    path = re.sub(r"/{2,}", "/", path)
    if len(path) > 1:
        path = path.rstrip("/")
    qs = urllib.parse.urlencode(sorted(query))
    return urllib.parse.urlunsplit(("https", host, path, qs, ""))


def url_key(url: str) -> str:
    return sha1(canonical_url(url))


# ---------- fingerprint (rules 6.2) ----------
LEGAL = {"llc", "cjsc", "ojsc", "jsc", "ltd", "limited", "inc", "gmbh", "corp", "corporation", "co", "plc", "sa",
         "ag", "bv", "oy", "ab", "srl", "ооо", "зао", "оао", "ип", "սպը", "փբը", "բբը"}
TITLE_NOISE = {"remote", "yerevan", "armenia", "hybrid", "onsite", "on", "site", "m", "f", "d", "w", "x", "mfd", "mwd",
               "worldwide", "anywhere"}
PUNCT = re.compile(r"[^\w\s]", re.UNICODE)


def norm_company(s: str) -> str:
    return " ".join(w for w in PUNCT.sub(" ", (s or "").lower()).split() if w not in LEGAL)


def norm_title(s: str) -> str:
    return " ".join(w for w in PUNCT.sub(" ", (s or "").lower()).split() if w not in TITLE_NOISE)


def fingerprint(company: str, title: str) -> str:
    return sha1(norm_company(company) + "|" + norm_title(title))


def word_in(word: str, text: str) -> bool:
    """Whole-word / whole-phrase, case-insensitive match."""
    return re.search(r"(?<![\w])" + re.escape(word.lower()) + r"(?![\w])", text.lower()) is not None
