## How it runs

Twice a day (11:00 and 19:00 Yerevan time), a Claude Code scheduled task follows [RUN.md](RUN.md):
collect posts (`python -m jobsearch collect`), judge them against `requirements/`, search the web, merge (`python -m jobsearch merge`), then commit and push `data/`.

Pages: [dev.html](dev.html), [qa.html](qa.html), [sources.html](sources.html). Open them through a local server, `python3 -m http.server 8000`, or on GitHub Pages.

Run it by hand: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then follow RUN.md.

## Roadmap

- [x] Requirements files for Dev and QA
- [x] Data rules and JSON Schemas
- [x] Results pages
- [x] Search pipeline: collectors, filtering, AI scoring, deduplication
- [x] Sources page: link check of the careers list
- [x] Twice-daily schedule (Claude Code scheduled task)
- [ ] Hosting the pages (e.g. GitHub Pages)
- [ ] Optional: Telegram notification after each run
