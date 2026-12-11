"""Usage:
  python -m jobsearch collect   # step 1: gather posts -> work/collect.json
  python -m jobsearch merge     # step 3: apply work/decisions.json -> data/*.json
  python -m jobsearch status    # print what the last collect produced
Step 2 (judging posts and web search) is done by Claude Code, see RUN.md.
"""
import argparse
import json

from .common import WORK, load_json


def status():
    c = load_json(WORK / "collect.json")
    if not c:
        print("no work/collect.json yet")
        return
    print(json.dumps({k: c[k] for k in ("run_at", "cutoff_date", "found", "prefiltered_out", "deferred_to_next_run")}, indent=2))
    print(f"candidates: {len(c['candidates'])} | to browse: {len(c['browse'])} | errors: {len(c['errors'])}")


def main():
    ap = argparse.ArgumentParser(prog="jobsearch")
    ap.add_argument("command", choices=["collect", "merge", "status"])
    ap.add_argument("--limit-sources", type=int, help="only the first N links of the careers list (for trying it out)")
    a = ap.parse_args()
    if a.command == "collect":
        from .collect import main as run
        run(a.limit_sources)
    elif a.command == "merge":
        from .merge import main as run
        run()
    else:
        status()


if __name__ == "__main__":
    main()
