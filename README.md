## How it runs

Once a day at 18:00 Yerevan time, a Claude Code scheduled task (Sonnet model) follows [RUN.md](RUN.md):
its own web search across the job boards, hiring systems and channels it knows is the main source; the careers list is read automatically (`python -m jobsearch collect`) as extra help. Every find is judged against `requirements/`, then merged (`python -m jobsearch merge`), committed and pushed to `data/`.

Live pages: [Dev jobs](https://arguv.github.io/info/dev.html) · [QA jobs](https://arguv.github.io/info/qa.html) · [Sources](https://arguv.github.io/info/sources.html). They update a minute or two after each run's push. Locally: `python3 -m http.server 8000`.

Run it by hand: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then follow RUN.md.

The results pages hide jobs after their deadline or 14 days without a sighting, even between search runs. Expired jobs remain available through the status filter.

Run the offline regression checks with `.venv/bin/python -m unittest discover -s tests -v` and `node --test tests/jobs.test.cjs` (Node.js 18+).

## Roadmap

- [x] Requirements files for Dev and QA
- [x] Data rules and JSON Schemas
- [x] Results pages
- [x] Search pipeline: collectors, filtering, AI scoring, deduplication
- [x] Sources page: link check of the careers list
- [x] Daily schedule at 18:00 (Claude Code scheduled task, Sonnet)
- [x] Hosting the pages (GitHub Pages)
- [ ] Optional: Telegram notification after each run
