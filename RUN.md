# Twice-daily job search run

Instructions for Claude Code. They run at 11:00 and 19:00 Yerevan time, started by a scheduled task.
The person who owns this project gave a standing OK for each run to commit and push the data files listed in step 6, and only those.

Work in the project folder. Don't change code, requirements, rules or pages during a run. If something is broken, finish what you safely can, then report it.

## 1. Collect

```bash
.venv/bin/python -m jobsearch collect
```

This contacts many websites, so run it outside the sandbox. It writes `work/collect.json`.
If it fails completely (for example, no internet), stop and report. Don't commit anything.

## 2. Judge each candidate

Read `requirements/dev.md`, `requirements/qa.md` and `rules/job-data-rules.md`, then `work/collect.json`.

For every item in `candidates`, and for each role in its `roles`:

- Decide `matched` or `rejected` against that role's requirements file: the YAML header plus the profile text, including its "Scoring instructions for the LLM".
- Apply the location rules strictly:
  - **Job in Armenia:** remote, hybrid or on-site are all fine.
  - **Job outside Armenia:** remote only, worldwide or open to the region.
  - **Denied countries:** reject.
  - **Location unclear:** open the job page to check.
- Open the job page (`url`) when the title and description aren't enough, or to read the posted date, deadline, salary and work mode.
- **Official link:** if the post is on a job board, look for the same job on the company's own careers page or hiring system. Put it in `official_url`, and put the board link in `secondary_url`.
- If `possible_duplicates` lists a stored job that is the same position, set `same_as` to its `job_id`.
- Score 0–100. Anything under 60 counts as rejected.

## 3. Open the career pages in `browse`

These are company career pages whose jobs couldn't be read automatically. Open each one (they usually need a browser or JavaScript), and look for jobs matching either role. Judge them the same way and add them to `results`. List every page you opened in `browsed_sources` (use the `name`).

## 4. Search the web

Run searches for posts from the last 1–2 days. Add relevant finds to `results` the same way. Good queries:

- Dev:
  - `"PHP developer" Yerevan`
  - `"Symfony" OR "Laravel" developer remote Europe`
  - `site:staff.am PHP`
  - `site:job.am PHP`
  - `site:linkedin.com/jobs "PHP" Armenia`
  - `"Senior PHP" remote worldwide`
  - `"Engineering Manager" PHP remote`
- QA:
  - `"QA Automation" Yerevan`
  - `"QA engineer" Armenia`
  - `site:staff.am QA`
  - `site:linkedin.com/jobs "QA Automation" Armenia`
  - `"SDET" Java Selenium remote Europe`
  - `"QA Lead" remote worldwide`
- Armenian Telegram job channels, through their public `t.me/s/<channel>` pages.

Skip anything whose canonical URL appears in `data/dev.json` or `data/qa.json` (`urls` field). `merge` dedupes as well, so a few misses are fine. Set `"web_search_done": true` when this step is complete.

## 5. Write `work/decisions.json`, then merge

```json
{
  "run_at": "<copy run_at from work/collect.json exactly>",
  "web_search_done": true,
  "browsed_sources": ["Digitain", "Krisp"],
  "results": [
    {
      "role": "qa",
      "decision": "matched",
      "url": "https://staff.am/jobs/senior-qa-automation-engineer-123",
      "title": "Senior QA Automation Engineer",
      "company": "Acme",
      "score": 86,
      "reasons": ["Java + Selenium", "Yerevan hybrid"],
      "missing": ["Kubernetes"],
      "official_url": "https://boards.greenhouse.io/acme/jobs/123456",
      "secondary_url": "https://staff.am/jobs/senior-qa-automation-engineer-123",
      "posted_date": "2026-12-10",
      "deadline_date": null,
      "location": "Yerevan, Armenia",
      "work_mode": "hybrid",
      "employment_type": "Full-time",
      "salary": null,
      "source": "staff.am",
      "same_as": null
    },
    { "role": "dev", "decision": "rejected", "url": "https://...", "title": "...", "company": "..." }
  ]
}
```

Rules for this file:
- One result per post per role.
- Every candidate role gets a decision, either `matched` or `rejected`, so it isn't sent again.
- Use `null` for anything the post doesn't show. Never guess.
- Dates are `YYYY-MM-DD`. `work_mode` is `remote`, `hybrid`, `onsite` or `null`.

Then run:

```bash
.venv/bin/python -m jobsearch merge
```

It updates `data/dev.json`, `data/qa.json`, `data/seen-index.json` and `data/sources.json`, checks them against the schemas, and prints a `SUMMARY:` line. If the schema check fails, fix `work/decisions.json` and run merge again.

## 6. Commit and push

Stage only these paths, by name. Never use `git add -A` or `git add .`.

```bash
git add data/dev.json data/qa.json data/seen-index.json data/sources.json
git add -A samples 2>/dev/null || true   # only if merge removed samples/
git commit -m "Job search <YYYY-MM-DD HH:MM>: <SUMMARY line>"
git push
```

If the push fails (offline, or credentials), keep the commit and say so in the report. The next run pushes it along with its own.

## 7. Report

End with a short report:
- new jobs per role, with the best 3 (title, company, score);
- pages that failed or were blocked;
- whether the push worked.
