"""Offline integration checks: python -m unittest discover -s tests -v."""
import contextlib
import copy
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jobsearch import collect, merge
from jobsearch.common import FetchResult, fingerprint, load_json, save_json, url_key

RUN_AT = "2026-12-29T18:00:00+04:00"


def job(url, title="Senior PHP Developer", found_at=RUN_AT, **fields):
    return {
        "id": url_key(url), "fingerprint": fingerprint("Example", title),
        "title": title, "company": "Example", "urls": [url],
        "links": {"official": url, "secondary": None},
        "posted_date": None, "deadline_date": None,
        "found_at": found_at, "last_seen_at": RUN_AT,
        "status": "active", "source": "fixture", **fields,
    }


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="jobsearch-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data, self.work = self.root / "data", self.root / "work"
        self.hashes = {r: collect.load_requirements(r)[1] for r in ("dev", "qa")}
        for role in ("dev", "qa"):
            save_json(self.data / f"{role}.json", {
                "role": role, "last_search_at": None, "searches": [], "jobs": [],
            })
        save_json(self.data / "seen-index.json", {
            "updated_at": None, "requirements_hash": {}, "sources": {}, "entries": {},
        })
        for module in (collect, merge):
            for name, value in (("DATA", self.data), ("WORK", self.work)):
                patcher = patch.object(module, name, value)
                patcher.start()
                self.addCleanup(patcher.stop)
        self.output = contextlib.redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def collect_posts(self, posts):
        with patch.object(collect, "read_list", return_value=[]), \
                patch.object(collect, "run_feeds", return_value=(posts, [])), \
                patch.object(collect, "now_iso", return_value=RUN_AT), \
                patch.object(collect, "fetch", side_effect=AssertionError("unexpected network")):
            collect.main()
        return load_json(self.work / "collect.json")

    def test_offline_collection_preserves_sources_and_writes_handoff(self):
        sources = {"checked_at": "2026-12-28T18:00:00+04:00", "sources": []}
        save_json(self.data / "sources.json", sources)
        with patch.object(collect, "fetch", return_value=FetchResult("https://example.com", error="offline")), \
                patch.object(collect, "run_feeds", return_value=([], [])):
            collect.main()
        result = load_json(self.work / "collect.json")
        self.assertEqual(result["candidates"], [])
        self.assertEqual(result["errors"][0]["source"], "careers list")
        self.assertEqual(load_json(self.data / "sources.json"), sources)

    def test_existing_role_does_not_skip_other_role(self):
        url = "https://example.com/jobs/test"
        title = "Senior Software Engineer in Test (PHP)"
        existing = job(url, title)
        data = load_json(self.data / "qa.json")
        data["jobs"] = [existing]
        save_json(self.data / "qa.json", data)
        post = {"url": url, "title": title, "company": "Example", "source": "fixture",
                "location": "Armenia", "description": "PHP Selenium testing. " * 40}
        result = self.collect_posts([post])
        self.assertEqual(result["seen_again"], {"qa": [existing["id"]]})
        self.assertEqual(result["candidates"][0]["roles"], ["dev"])

    def test_existing_roles_still_skip_scoring(self):
        existing = job("https://example.com/jobs/test", "Senior Software Engineer in Test (PHP)")
        for role in ("dev", "qa"):
            data = load_json(self.data / f"{role}.json")
            data["jobs"] = [existing]
            save_json(self.data / f"{role}.json", data)
        result = self.collect_posts([{**existing, "url": existing["urls"][0]}])
        self.assertEqual(result["candidates"], [])
        self.assertEqual(set(result["seen_again"]), {"dev", "qa"})

    def run_merge(self, results):
        save_json(self.work / "collect.json", {
            "run_at": RUN_AT, "candidates": [], "sources_checked": [],
            "found": len(results), "requirements_hash": self.hashes,
        })
        save_json(self.work / "decisions.json", {"run_at": RUN_AT, "results": results})
        with patch.object(merge, "ROOT", self.root):
            # Keep schema validation pointed at the real project, while sample cleanup is isolated.
            schema = Path(merge.__file__).resolve().parent.parent / "schema"
            (self.root / "schema").symlink_to(schema, target_is_directory=True)
            merge.main()

    def test_merge_repairs_seen_references_and_new_count(self):
        results = [{
            "role": "dev", "decision": "matched", "url": f"https://example.com/board/{i}",
            "title": title, "company": "Example", "score": 80,
            "official_url": "https://example.com/careers/shared",
        } for i, title in enumerate(("Senior PHP Developer", "PHP Engineering Manager"))]
        self.run_merge(results)
        data = load_json(self.data / "dev.json")
        self.assertEqual(len(data["jobs"]), 1)
        self.assertEqual(data["searches"][0]["new"], 1)
        survivor = data["jobs"][0]
        self.assertEqual(survivor["id"], url_key(results[0]["url"]))
        self.assertEqual(len(survivor["urls"]), 3)
        for entry in load_json(self.data / "seen-index.json")["entries"].values():
            self.assertEqual(entry["decisions"]["dev"]["job_id"], survivor["id"])

    def test_duplicate_bridge_merges_all_connected_jobs(self):
        a = job("https://example.com/a", "Senior PHP Developer", "2026-12-20T18:00:00+04:00")
        b = job("https://example.com/b", "PHP Engineering Manager", "2026-12-21T18:00:00+04:00")
        c = job("https://example.com/c", "PHP Architect",
                urls=["https://example.com/c", a["urls"][0], b["urls"][0]])
        kept, redirects = merge.deduplicate([c, b, a])
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["id"], a["id"])
        self.assertEqual(redirects, {b["id"]: a["id"], c["id"]: a["id"]})
        self.assertEqual(set(kept[0]["urls"]), {
            "https://example.com/a", "https://example.com/b", "https://example.com/c",
        })

    def test_duplicate_preserves_identity_dates_and_labelled_links(self):
        a = job("https://example.com/a", found_at="2026-12-20T18:00:00+04:00",
                links={"official": None, "secondary": "https://example.com/a"},
                posted_date="2026-12-19", last_seen_at="2026-12-20T18:00:00+04:00", status="expired")
        b = job("https://example.com/b", posted_date="2026-12-18", score=85)
        original = copy.deepcopy(a)
        kept, _ = merge.deduplicate([b, a])
        survivor = kept[0]
        for field in ("id", "fingerprint", "found_at"):
            self.assertEqual(survivor[field], original[field])
        self.assertEqual(survivor["posted_date"], "2026-12-18")
        self.assertEqual(survivor["last_seen_at"], RUN_AT)
        self.assertEqual(survivor["links"]["official"], "https://example.com/b")
        self.assertEqual(survivor["status"], "active")
        self.assertEqual(survivor["score"], 85)


if __name__ == "__main__":
    unittest.main()
