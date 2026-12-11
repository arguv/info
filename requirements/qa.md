---
# QA job requirements
# The YAML header drives the fast keyword pre-filter.
# The free text below it is sent to the LLM scorer as the candidate profile.
# Edit freely: the search reads this file on every run.

track: qa

roles:
  # Titles that count as a match (case-insensitive, partial match)
  primary:
    - QA Engineer
    - Senior QA Engineer
    - QA Automation Engineer
    - Automation QA Engineer
    - Test Automation Engineer
    - SDET
    - Software Development Engineer in Test
    - Quality Assurance Engineer
    - Quality Engineer
    - Software Test Engineer
    - Java Automation QA
  secondary:
    - Lead QA Engineer
    - QA Lead
    - QA Team Lead
    - Test Lead
    - Automation Lead
    - QA Architect
    - QA Analyst
    - Performance Test Engineer
    - Manual and Automation QA
  management:
    - QA Manager
    - Test Manager
    - Quality Manager
    - QA Engineering Manager
    - Head of QA
    - Head of Quality
    - Director of QA
    - QA Director

title_keywords:
  # Fast filter: a post's title must contain one of these to be considered
  - qa
  - quality
  - test
  - tester
  - testing
  - sdet
  - automation engineer
  - automation lead

seniority:
  # Four accepted levels; words that signal each one in a title or post
  accept:
    middle: [Middle, Mid, Mid-level, Regular]
    senior: [Senior, Sr, Principal]
    leadership: [Lead, Team Lead, Test Lead, QA Lead, Automation Lead, Architect]
    management: [Manager, Test Manager, QA Manager, Head of, Director]
  reject: [Intern, Internship, Junior, Jr, Trainee, Entry level, Graduate]

skills:
  # A post must mention at least one of these to pass the pre-filter
  must_have_any:
    - QA
    - Quality Assurance
    - Test Automation
    - Testing
    - SDET
  # Each one found raises the score
  strong:
    - Java
    - Selenium
    - Selenium WebDriver
    - TestNG
    - Playwright
    - REST Assured
    - Postman
    - API testing
    - JMeter
    - Performance testing
    - Load testing
    - Cucumber
    - BDD
    - SQL
    - Regression testing
    - Cross-browser testing
    - Test strategy
    - Test plan
  nice_to_have:
    - GitHub Actions
    - Jenkins
    - CI/CD
    - Git
    - Jira
    - Mobile testing
    - End-to-end testing
    - Exploratory testing
    - Root cause analysis
    - UAT
    - AI-assisted testing
    - Mentoring

domains:
  # Industries where the experience is directly relevant (score bonus)
  preferred:
    - Insurance
    - Insurtech
    - Enterprise software
    - SaaS
    - HR tech
    - Logistics
    - Fintech
  neutral:
    - E-commerce
    - Healthcare
    - Media

location:
  # Candidate is based in Yerevan, Armenia (Asia/Yerevan, UTC+4)
  home: Yerevan, Armenia

  # Job located in Armenia: any work mode is fine
  armenia:
    accept_work_modes: [remote, hybrid, onsite]

  # Job located outside Armenia: remote only
  outside_armenia:
    accept_work_modes: [remote]
    remote_scope:
      best: Worldwide / work from anywhere
      # "In this region": areas whose working hours overlap with UTC+4
      accept_regions:
        - Armenia
        - Caucasus (Georgia, Azerbaijan)
        - Europe
        - EMEA
        - CIS
        - Middle East
        - Central Asia
      reject:
        - Remote limited to residents of one country that isn't Armenia (US-only, UK-only, Germany-only…)
        - Remote limited to the EU/EEA, US, Americas, LATAM or APAC
    relocation: no   # outside Armenia the job must be remote, so relocation offers are rejected

  # Always rejected: jobs located in these countries, or remote jobs open only
  # to people there. (A worldwide-remote job is still fine whatever the
  # company's head office.)
  denied_countries:
    - China
    - India
    - Philippines
    - Indonesia
    - Pakistan
    - Vietnam
    - Malaysia
    - Mexico
    - Brazil

employment:
  accept: [Full-time, Contract, B2B]
  reject: [Unpaid, Internship, Commission-only]

timezone:
  # Overlap that can be worked from UTC+4
  # Used for remote jobs that name a time zone instead of a region
  acceptable_utc_offsets: [-1, 0, 1, 2, 3, 4, 5, 6]

salary:
  # Leave a field null to ignore it. Posts with no salary are NOT rejected.
  min_usd_monthly: null
  currency_note: "USD/EUR/AMD all accepted; convert before comparing"

exclude_keywords:
  # Any of these in the title drops the post immediately
  - PHP Developer      # covered by requirements/dev.md
  - Backend Developer
  - Frontend Developer
  - Full Stack Developer
  - DevOps Engineer
  - Data Scientist
  - Game Tester        # usually low-paid manual play-testing
  - Crowd testing
  - Sales
  - Recruiter
  - Manufacturing
  - Inspector
  - Supplier Quality
  - Quality Supervisor
  - Quality Control
  - Quality Technician
  - Hardware
  - Rack
  - Machine Learning
  - Asset Quality
  - Clinical
  - Food
  - Construction
  - Mechanical
  - Electrical
  - Data Quality

languages:
  - Armenian (native)
  - English (upper-intermediate)
  - Russian (upper-intermediate)   # Russian-speaking teams are fine

scoring:
  # Minimum LLM score (0–100) for a post to be saved to data/qa.json
  threshold: 60
---

# Candidate profile (sent to the LLM scorer)

Senior QA / Automation QA engineer with **10+ years in Quality Assurance** (working since 2007) and **4+ years of hands-on test automation**. Tests complex **web, desktop and mobile** applications and owns quality end to end. Based in **Yerevan, Armenia**. Languages: Armenian (native), English (upper-intermediate), Russian (upper-intermediate).

## Core strengths
- **UI automation**: Java, Selenium WebDriver, TestNG, Playwright, Cucumber (BDD); builds and maintains scalable frameworks, parallel execution, cross-browser runs
- **API testing**: REST Assured, Postman (status codes, response data, business rules, third-party integrations)
- **Performance testing**: Apache JMeter (load test design, bottleneck analysis)
- **Data**: SQL
- **CI/CD and tools**: Git, GitHub Actions, Jenkins, SVN, Jira, Mantis, Trello; IntelliJ IDEA, Eclipse, Cursor
- **AI-assisted testing**: Codex, GitHub Copilot, Claude Code for test scenarios, automation code and failure analysis
- **Process**: test strategies and plans, requirements traceability, functional/integration/regression/exploratory/E2E/UAT testing, defect triage and root cause analysis, release readiness
- Mentors other QA engineers
- Certification: Automated Testing in Java (EPAM Systems)

## Track record
- **Procode LLC** (2019–2026): Senior QA / Automation QA. Owned quality for four products: a template builder (web and mobile), an **insurance management system**, an employee performance evaluation app and a claim damage photo mobile app. Java + Selenium + TestNG frameworks, Postman API testing, JMeter, release readiness, mentoring.
- **ITEM LLC** (2014–2019): Senior QA / Automation Engineer on an enterprise production workflow web portal (Java + Selenium automation, load testing, regression cycles).
- **Virtual Solution Global Services** (2007–2014): QA Engineer for web and mobile products, including an encrypted email platform and a shipment tracking system; contributed to ISO 9001:2008 certification.

## What a great match looks like
- **Senior Automation QA / SDET** role with **Java + Selenium/TestNG** or Playwright
- A mix of UI automation, API testing (REST Assured/Postman) and some performance testing
- Product company (SaaS, insurance, enterprise, fintech, logistics) rather than outsourced manual testing
- **In Armenia**: remote, hybrid or on-site are all fine
- **Outside Armenia**: remote only, ideally worldwide, or open to this region (Europe, EMEA, CIS, Caucasus, Middle East, Central Asia)
- **Middle, Senior, Lead or management** level: QA Lead, Test Lead, QA Manager and Head of QA roles all count
- Ownership of test strategy and release quality; mentoring and leading QA engineers

## Weaker matches (score lower, don't drop automatically)
- Manual-only QA roles (acceptable if senior and well paid)
- Automation roles that only use JavaScript/TypeScript or Python (Playwright/Cypress) with no Java
- Roles that require native-level English

## Not a match
- Developer roles (backend, frontend, DevOps) even if they mention testing
- Junior positions, internships, unpaid or crowd-testing work
- Jobs outside Armenia that are on-site or hybrid, or that need relocation
- Remote roles limited to one country (other than Armenia) or to the EU, US, Americas, LATAM or APAC
- Jobs located in, or open only to people in: China, India, Philippines, Indonesia, Pakistan, Vietnam, Malaysia, Mexico, Brazil

## Scoring instructions for the LLM
Return JSON: `{"score": 0-100, "reasons": [...], "missing": [...], "seniority": "...", "remote": true/false/null}`.
- +Stack: Java + Selenium/TestNG is the core; Playwright, REST Assured, Postman, JMeter and Cucumber are strong bonuses.
- +Scope: automation plus API testing scores highest, then automation only, then manual only.
- +Level: middle, senior, lead and management roles are all valid; don't lower the score for a management title.
- +Location: worldwide remote and any job in Armenia score highest; remote open to the region is next.
- Location rules are strict: a job outside Armenia that isn't remote, or that is in a denied country, gets score 0.
- −Penalize junior seniority, developer roles, and a stack with no overlap at all (e.g. only Cypress + Python).
