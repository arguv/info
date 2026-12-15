# Daily job search run

Instructions for Claude Code. They run daily at 18:00 Yerevan time, started by a scheduled task.
The person who owns this project gave a standing OK for each run to commit and push the data files listed in step 6, and only those.

Work in the project folder. Don't change code, requirements, rules or pages during a run. If something is broken, finish what you safely can, then report it.

## Where to search: your own sources first

**Your own search is the main source of jobs.** Search the way you would without any list: the job boards, hiring systems, communities and channels you know, for Armenia and for remote work open to this region. Spend most of the run here.

The careers list (https://arguv.github.io/book/list.html) is **extra help only**. `collect` reads it automatically, so it costs little. It reads only the **Sites** section of that page. The **Ignore** section is skipped: never open or check the links listed there. Use it to catch companies or sites you might have missed, not as the place to search.

## 1. Collect (automatic, quick)

```bash
.venv/bin/python -m jobsearch collect
```

This contacts many websites, so run it outside the sandbox. It writes `work/collect.json`: posts found on the careers list, public hiring systems and a few remote-job feeds.
If running it outside the sandbox is refused or not possible, run it inside the sandbox instead. If it can't reach the careers list, it still writes `work/collect.json` (with few or no candidates) and leaves `data/sources.json` as it was.

**Don't stop when collect gets little or nothing.** Go on with step 2: your own web search is the main source anyway. Mention the collect problem in the report.
Stop without committing only if `work/collect.json` wasn't written at all, or if web search doesn't work either.

## 2. Search on your own (the main step)

Read `requirements/dev.md`, `requirements/qa.md` and `rules/job-data-rules.md` first, so you know what to look for.

Then search widely for posts from the last 1–2 days (on the first run of a new source, up to 14 days). Use web search and open the pages. Choose the sites yourself; this list is a starting point, not a limit:

- **Armenia:** staff.am, job.am, hr.am, careercenter.am, list.am (jobs), LinkedIn Jobs (Armenia / Yerevan), Armenian tech companies' own careers pages, Armenian Telegram job channels (public `t.me/s/<channel>` pages; find active channels by searching), Facebook and LinkedIn posts from Armenian recruiters.
- **Remote, open to this region:** LinkedIn Jobs (remote EMEA / Europe), Wellfound, Working Nomads, We Work Remotely, Remote OK, Remotive, Himalayas, Remote Rocketship, EU Remote Jobs, Jobspresso, JustRemote, Arc.dev, Welcome to the Jungle, Hacker News "Who is hiring" thread, Habr Career and Getmatch (remote, outside Russia), relocate-free remote boards you know.
- **Stack-specific:** LaraJobs, Symfony jobs, Drupal jobs (jobs.drupal.org), PHP job boards and newsletters; QA/testing communities and boards (Ministry of Testing jobs, SDET/automation boards).
- **iGaming:** Dev background is iGaming, so check iGaming job boards and big iGaming companies hiring remote or in Yerevan.
- **Hiring systems directly:** searches such as `site:boards.greenhouse.io`, `site:jobs.lever.co`, `site:jobs.ashbyhq.com`, `site:apply.workable.com` with the role and "remote" or "Armenia".

Example queries (make your own as well):

- Dev: `"PHP developer" Yerevan`, `"Senior PHP" remote EMEA`, `Symfony OR Laravel developer remote Europe`, `"Engineering Manager" PHP remote`, `site:jobs.lever.co PHP remote`, `"Drupal developer" remote`.
- QA: `"QA Automation" Yerevan`, `"QA engineer" Armenia`, `"SDET" Java Selenium remote Europe`, `"QA Lead" remote worldwide`, `"Head of QA" remote EMEA`, `site:boards.greenhouse.io "QA Automation" remote`.

Judge every find as in step 3 and add it to `results`. Skip anything whose canonical URL is already in `data/dev.json` or `data/qa.json` (`urls` field); `merge` dedupes as well, so a few misses are fine. Set `"web_search_done": true` when this step is complete.

## 3. Judge the candidates from collect

For every item in `candidates` of `work/collect.json`, and for each role in its `roles`:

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

The same rules apply to the jobs you found in step 2.

## 4. Careers-list pages in `browse` (extra, keep it short)

These are a few career pages from the list that couldn't be read automatically. Open them quickly and look for jobs matching either role. Add finds to `results` and list every page you opened in `browsed_sources` (use the `name`). Don't spend long here; step 2 matters more.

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
