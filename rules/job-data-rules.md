# Job data rules

These rules say what the search stores for every job it finds, and how.
The machine-readable versions are [schema/jobs.schema.json](../schema/jobs.schema.json) and [schema/seen-index.schema.json](../schema/seen-index.schema.json): every write must pass them.

## 1. Files

| Role        | Requirements file             | Results file              |
|-------------|-------------------------------|---------------------------|
| Dev         | `requirements/dev.md`         | `data/dev.json`           |
| QA          | `requirements/qa.md`          | `data/qa.json`            |
| Both        | n/a                           | `data/seen-index.json` (every post ever processed; see section 6) |

- One JSON file per role. A job matched by both roles is stored in both files.
- Files are UTF-8 with 2-space indentation.
- A run never deletes jobs. It adds new ones and updates the ones already stored (see section 5).

## 2. File structure

```json
{
  "role": "qa",
  "last_search_at": "2026-12-11T19:00:00+04:00",
  "searches": [ ...one entry per run... ],
  "jobs": [ ...one entry per job... ]
}
```

| Field            | Required | Meaning |
|------------------|----------|---------|
| `role`           | yes      | `dev` or `qa` |
| `last_search_at` | yes      | Date and time of the latest run; `null` before the first run |
| `searches`       | yes      | Log of runs (newest first, keep the last 60, which is 60 days at one run a day) |
| `jobs`           | yes      | All jobs found, newest first |

### Search log entry

| Field          | Required | Meaning |
|----------------|----------|---------|
| `searched_at`  | yes      | Date and time the run started |
| `sources`      | yes      | Names of the sources checked in this run |
| `found`        | yes      | Posts collected before filtering |
| `matched`      | yes      | Posts that passed the requirements |
| `new`          | yes      | Matched posts not already in the file |
| `errors`       | no       | Sources that failed, with a short reason |

## 3. Job entry

| Field             | Required | Type / format | Meaning |
|-------------------|----------|---------------|---------|
| `id`              | yes      | string        | SHA-1 of the first canonical URL the job was found at. Set once when the job is first stored and **never changed**, even if an official link is found later |
| `fingerprint`     | yes      | string        | SHA-1 of normalized company + normalized title (section 6.2). Used to spot the same job behind different URLs |
| `urls`            | yes      | URL[]         | Every canonical URL this job has been seen at (official, boards, LinkedIn, Telegram…). No repeats |
| `title`           | yes      | string        | Position title exactly as posted |
| `company`         | yes      | string        | Company name; `"Unknown"` only if the post really doesn't say |
| `links.official`  | yes*     | URL or `null` | Where the company itself posted it: its career site or its ATS page (Greenhouse, Lever, Ashby, Workable, etc.) |
| `links.secondary` | yes*     | URL or `null` | Where the search found it: job board, LinkedIn, Telegram channel, etc. |
| `posted_date`     | yes      | date or `null`| Date the job was published, if the post shows it |
| `deadline_date`   | yes      | date or `null`| Application deadline, if the post shows it |
| `found_at`        | yes      | date-time     | Date and time of the run that first found the job |
| `last_seen_at`    | yes      | date-time     | Date and time of the latest run that still saw the job |
| `source`          | yes      | string        | Name of the source where it was found, e.g. `staff.am`, `linkedin`, `telegram:@channel` |
| `location`        | no       | string        | As posted, e.g. `Yerevan, Armenia`, `Remote (EMEA)` |
| `work_mode`       | no       | enum          | `remote`, `hybrid`, `onsite` or `null` if unclear |
| `employment_type` | no       | string        | e.g. `Full-time`, `Contract` |
| `salary`          | no       | string        | As posted, e.g. `$2000–2500 / month`; `null` if not shown |
| `score`           | no       | 0–100         | Match score from the requirements check |
| `reasons`         | no       | string[]      | Why it matches |
| `missing`         | no       | string[]      | Requirements the job doesn't meet |
| `status`          | yes      | enum          | `new`, `active`, `expired` (see section 5) |
| `reopened_at`     | no       | date-time     | Set when an expired job shows up again (section 6.4) |

\* At least one of `links.official` and `links.secondary` must be a URL. Both are preferred.

## 4. Formats

- **Date and time** (`found_at`, `last_seen_at`, `searched_at`, `last_search_at`): ISO 8601 with the Armenia offset, e.g. `2026-12-11T11:00:00+04:00`.
- **Dates** (`posted_date`, `deadline_date`): `YYYY-MM-DD`. Convert relative dates ("3 days ago") using the run date. If only a month is known, leave the field `null` rather than guess.
- **Links**: full `https://` URLs. Remove tracking parameters (`utm_*`, `ref`, `trk`, `refId`, etc.). Never store a link that requires logging in when a public one exists.
- **Text**: trim whitespace. Keep the original language (Armenian, Russian or English).

## 5. Rules for each run

1. **Find the official link.** When a job is found on a board or social site, look for the same job on the company's own career page or ATS. If found, that URL is `links.official` and the board URL is `links.secondary`. If the job was found directly on the company site, `links.secondary` is another place it's posted, or `null`.
2. **Duplicates.** A job is stored only once, no matter how many runs or sites find it. Before adding anything, run the duplicate check in section 6.
3. **New job.** Add it with `status: "new"`, and set `found_at` and `last_seen_at` to this run's time.
4. **Seen again.** Update `last_seen_at`, fill in any field that was `null` and is now known, and set `status: "active"` (a job is `new` only in the run that found it).
5. **Expired.** Set `status: "expired"` when the deadline has passed, or when the job hasn't been seen for 14 days, or when its official link returns 404 or a "position closed" page. Expired jobs stay in the file.
6. **Order.** Sort `jobs` by `found_at`, newest first.
7. **Never invent data.** If the post doesn't show a value, store `null`.

## 6. Preventing duplicates

A job found again (tomorrow, next week, on another site) must **update** the stored entry, never create a second one.

### 6.1 Canonical URL

Every URL is converted to one canonical form before it's compared or stored:

1. Lowercase the scheme and host, force `https`, drop `www.` and mobile prefixes (`m.`, `mobile.`).
2. Remove tracking parameters (`utm_*`, `ref`, `refId`, `trk`, `trackingId`, `src`, `source`, `gh_src`, `lever-source`, `fbclid`, `gclid`), the `#fragment` and any trailing `/`.
3. Reduce known sites to their job ID:

| Site | Canonical form |
|------|----------------|
| LinkedIn | `https://linkedin.com/jobs/view/<numeric id>` (also from `currentJobId=` links) |
| Greenhouse | `https://boards.greenhouse.io/<company>/jobs/<id>` (also from `job-boards.greenhouse.io` and `?gh_jid=` links) |
| Lever | `https://jobs.lever.co/<company>/<uuid>` (drop `/apply`) |
| Ashby / Workable | the job page URL without `/application` or `/apply` |
| staff.am, job.am, hr.am | the job page URL with the language prefix removed (`/en/`, `/hy/`, `/ru/`) |
| Telegram | `https://t.me/<channel>/<message id>` (drop `/s/`) |

### 6.2 Fingerprint

`fingerprint = sha1(normalize(company) + "|" + normalize(title))`

- **Company:** lowercase, remove punctuation and legal suffixes (`LLC`, `CJSC`, `LTD`, `Inc`, `GmbH`, `ООО`, `ЗАО`, `ՍՊԸ`, `ՓԲԸ`), collapse spaces.
- **Title:** lowercase, remove punctuation, gender markers (`m/f/d`, `m/w/d`), and location or work-mode words added to the title (`remote`, `yerevan`, `armenia`, `hybrid`), collapse spaces. Keep seniority words: "Senior QA" and "Middle QA" are different jobs.

### 6.3 Duplicate check (in this order)

| Step | Match when… | Result |
|------|-------------|--------|
| 1 | The post's canonical URL is in some job's `urls` | Same job |
| 2 | The post's `fingerprint` equals some job's `fingerprint` | Same job |
| 3 | Same normalized company, title similarity ≥ 90%, and the stored job was seen in the last 45 days | Same job |
| 4 | Same normalized company, title similarity 75–90% | Ask the LLM to compare both descriptions; "same job" → same job |
| — | None of the above | New job |

When a post matches a stored job:
- add its canonical URL to `urls`;
- fill `links.official` if it was `null` and this URL is the company's own; fill `links.secondary` the same way;
- keep the earliest `posted_date`, fill any `null` field that is now known, update `last_seen_at`;
- never change `id`, `found_at` or `fingerprint`.

### 6.4 Reposted jobs

If a post matches a job whose status is `expired`, don't add a new entry. Set `status: "active"`, set `reopened_at` to this run's time and update `last_seen_at`. The job keeps its original `found_at`.

### 6.5 Seen index (`data/seen-index.json`)

One shared file remembers **every post the search has processed**, including posts that were rejected, so later runs don't open, score or store them again.

- Key: SHA-1 of the canonical URL. Each entry holds the `fingerprint`, `first_seen`, `last_seen` and a decision for each role: `matched` (with the `job_id`) or `rejected`.
- `requirements_hash` records a hash of each requirements file. If a requirements file changes, that role's `rejected` decisions are checked again on their next sighting, because the new rules might accept them.
- Remove `rejected` entries not seen for 60 days. Keep `matched` entries as long as the job is in a results file.

### 6.6 Final check before saving

Before writing a results file, the run checks that no two jobs share an `id`, a `fingerprint` or any URL in `urls`. If they do, it merges them using 6.3 and logs the merge in the search entry's `errors` list.

## 7. Making the search cheaper with this data

The stored data also lets each run do less work:

1. **Only look for new posts.** Ask each source only for posts published since `last_search_at` minus 1 day (to cover late indexing). Use API `since`/date filters, RSS publish dates, and "past 24 hours" filters on search engines.
2. **Skip before opening.** Most list pages show title, company and link. Canonicalize the link and check the seen index and fingerprints **before** opening the job page or calling the LLM. Most posts stop here at no cost.
3. **Stop paging early.** For a source sorted newest first, stop paging as soon as a whole page is already in the seen index.
4. **Remember each source's position.** Store per-source state in the seen index (`sources.<name>.last_checked_at` and the newest item ID seen), so the next run starts where this one stopped.
5. **Score once.** The LLM scores a post once per role. A post seen again is never rescored unless its requirements file has changed.

## 8. Example job

```json
{
  "id": "3f1c9a0d6e8b2a4f5c7d9e1b3a5c7e9f1a3b5c7d",
  "fingerprint": "9b2e4c1f0a7d3e5b8c6a1f2e4d7b9c0a3e5f8d1b",
  "title": "Senior QA Automation Engineer (Java)",
  "company": "Acme Software",
  "links": {
    "official": "https://boards.greenhouse.io/acme/jobs/123456",
    "secondary": "https://staff.am/jobs/senior-qa-automation-engineer-123"
  },
  "urls": [
    "https://staff.am/jobs/senior-qa-automation-engineer-123",
    "https://boards.greenhouse.io/acme/jobs/123456",
    "https://linkedin.com/jobs/view/3912345678"
  ],
  "posted_date": "2026-12-09",
  "deadline_date": "2027-01-09",
  "found_at": "2026-12-11T11:00:00+04:00",
  "last_seen_at": "2026-12-11T19:00:00+04:00",
  "source": "staff.am",
  "location": "Yerevan, Armenia",
  "work_mode": "hybrid",
  "employment_type": "Full-time",
  "salary": null,
  "score": 86,
  "reasons": ["Java + Selenium + TestNG", "API testing with REST Assured", "Yerevan hybrid"],
  "missing": ["Kubernetes experience"],
  "status": "active"
}
```
