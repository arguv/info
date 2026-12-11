---
# Dev (software engineering) job requirements
# The YAML header drives the fast keyword pre-filter.
# The free text below it is sent to the LLM scorer as the candidate profile.
# Edit freely: the search reads this file on every run.

track: dev

roles:
  # Titles that count as a match (case-insensitive, partial match)
  primary:
    - PHP Developer
    - PHP Engineer
    - Backend Developer
    - Backend Engineer
    - Software Engineer
    - Senior Software Engineer
    - Senior PHP Developer
    - Symfony Developer
    - Laravel Developer
    - Drupal Developer
    - Drupal Engineer
    - Full Stack Developer
    - Full Stack Engineer
  secondary:
    - Lead PHP Developer
    - Lead Backend Engineer
    - Tech Lead
    - Team Lead (PHP)
    - Staff Engineer
    - Principal Engineer
    - Software Architect
    - Platform Engineer
  management:
    - Engineering Manager
    - Development Manager
    - Head of Engineering
    - Head of Development
    - Head of Backend
    - Director of Engineering
    - VP of Engineering
    - CTO

title_keywords:
  # Fast filter: a post's title must contain one of these to be considered
  - php
  - symfony
  - laravel
  - drupal
  - backend
  - back-end
  - back end
  - full stack
  - full-stack
  - fullstack
  - software engineer
  - software developer
  - web developer
  - engineering manager
  - development manager
  - head of engineering
  - head of development
  - head of backend
  - tech lead
  - team lead
  - technical lead
  - architect
  - cto

seniority:
  # Four accepted levels; words that signal each one in a title or post
  accept:
    middle: [Middle, Mid, Mid-level, Regular]
    senior: [Senior, Sr, Staff, Principal]
    leadership: [Lead, Team Lead, Tech Lead, Lead Developer, Lead Engineer, Architect]
    management: [Manager, Engineering Manager, Head of, Director, VP, CTO]
  reject: [Intern, Internship, Junior, Jr, Trainee, Entry level, Graduate]

skills:
  # A post must mention at least one of these to pass the pre-filter
  must_have_any:
    - PHP
    - Symfony
    - Laravel
    - Drupal
  # Each one found raises the score
  strong:
    - PHP 7
    - PHP 8
    - Symfony
    - Laravel
    - Drupal
    - REST API
    - Microservices
    - PostgreSQL
    - MySQL
    - Redis
    - Docker
    - GitLab CI
    - CI/CD
    - Jenkins
    - Linux
    - Doctrine
    - Eloquent
    - OOP
    - SOLID
    - Design Patterns
    - Clean Code
    - Code Review
    - Third-party API integrations
  nice_to_have:
    - TypeScript
    - JavaScript
    - SOAP
    - Stripe
    - Payment gateways
    - HubSpot
    - CRM integrations
    - Zapier
    - Kibana
    - Grafana
    - ELK
    - Catchpoint
    - Observability
    - Monitoring
    - F5
    - Akamai
    - CDN
    - Shell scripting
    - Bash
    - GitHub
    - Bitbucket
    - Incident response
    - On-call
    - Root cause analysis
    - Software architecture
    - Kubernetes
    - RabbitMQ
    - Kafka
    - AWS
    - AI-assisted development

domains:
  # Industries where the experience is directly relevant (score bonus)
  preferred:
    - iGaming
    - Gaming
    - Betting
    - Sportsbook
    - Casino
    - E-commerce
    - Fintech
    - Payments
    - Banking
    - Marketplaces
  neutral:
    - SaaS
    - Media
    - Marketing tech
    - CRM / marketing automation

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
  - Java Developer
  - .NET
  - C#
  - iOS
  - Android
  - Data Scientist
  - Machine Learning Engineer
  - QA Engineer        # covered by requirements/qa.md
  - Manual Tester
  - Sales
  - Recruiter
  - Business Development
  - Sales Engineer
  - Hardware
  - Firmware
  - Embedded
  - Mechanical
  - Electrical

languages:
  - Armenian (native)
  - Russian (fluent)               # Russian-speaking teams are fine
  - English (B2, upper-intermediate)

scoring:
  # Minimum LLM score (0–100) for a post to be saved to data/dev.json
  threshold: 60
---

# Candidate profile (sent to the LLM scorer)

**Senior Software Engineer** with **11+ years** of experience designing, developing and maintaining web applications and backend systems, mainly **PHP backend**, in **iGaming/betting** and **e-commerce**. Based in **Yerevan, Armenia**. Languages: Armenian (native), Russian (fluent), English (B2).

## Core strengths
- **PHP 7/8**: Symfony (primary), Laravel, Drupal; earlier CodeIgniter and WordPress
- OOP, SOLID, design patterns, clean code, code review; contributes to software architecture and technical decisions
- Complex backend services, REST and SOAP APIs, third-party integrations (game providers, banking systems, Stripe, HubSpot, PipelineDeals, Mailchimp, Typeform, Wufoo, Zapier)
- PostgreSQL, MySQL, Redis, Doctrine ORM, Eloquent ORM
- Docker, GitLab CI, Jenkins, CI/CD pipelines; Git (GitLab, GitHub, Bitbucket); Linux, shell scripting, CLI
- Monitoring and infrastructure: Kibana, Grafana, Catchpoint; F5 load balancer, Akamai CDN
- Production support: incident response, on-call, root cause analysis, troubleshooting high-traffic systems
- Frontend when needed: JavaScript, TypeScript, AngularJS, jQuery
- AI-assisted development (GitHub Copilot, OpenAI Codex), always reviewing generated code
- Education: MSc and BSc in Cybernetics, State Engineering University of Armenia

## Track record
- **Sportserve** (2020–present, remote): iGaming platform in PHP/Symfony/Drupal, 10,000+ daily users. Owns backend features from investigation through release and post-release monitoring; monitors 10+ services with Kibana/Grafana; on-call one week per month; third-party provider integrations.
- **Nexgeon GmbH** (2018–2020): Symfony/Laravel e-commerce content platforms with 7M+ monthly users; product data sync and partner shop integrations.
- **Incredo** (2017–2018): Laravel marketing/e-commerce, HubSpot, Stripe, 1C, banking integrations over SOAP; **led and mentored 4–5 junior developers** across 2 concurrent projects.
- **Cretrix** (2016–2017): Laravel + AngularJS website builder (1000+ users), Facebook Instant Articles and social media APIs.
- **Web Foundation** (2014–2016): CodeIgniter/WordPress client projects with CRM and forms API integrations.

## What a great match looks like
- A **Middle, Senior, Lead or management** role on a **PHP backend** team, ideally **Symfony** or Laravel (Engineering Manager, Head of Engineering and Tech Lead roles count)
- Product company in **iGaming, betting, e-commerce or fintech**
- **In Armenia**: remote, hybrid or on-site are all fine
- **Outside Armenia**: remote only, ideally worldwide, or open to this region (Europe, EMEA, CIS, Caucasus, Middle East, Central Asia)
- Scale and reliability work: high traffic, microservices, performance, observability
- Ownership across the full lifecycle (build, review, deploy, monitor, on-call)

## Weaker matches (score lower, don't drop automatically)
- Full-stack roles where most of the work is frontend (React/Vue heavy)
- Pure DevOps/SRE roles with little coding
- Agencies doing small WordPress sites

## Not a match
- Non-PHP backend roles (Java, .NET, Go, Python) unless PHP is explicitly a plus
- Junior positions, internships, unpaid work
- Jobs outside Armenia that are on-site or hybrid
- Remote roles limited to one country (other than Armenia) or to the EU, US, Americas, LATAM or APAC
- Jobs located in, or open only to people in: China, India, Philippines, Indonesia, Pakistan, Vietnam, Malaysia, Mexico, Brazil

## Scoring instructions for the LLM
Return JSON: `{"score": 0-100, "reasons": [...], "missing": [...], "seniority": "...", "remote": true/false/null}`.
- +Stack: PHP, Symfony and Laravel are the core; Drupal is a bonus.
- +Domain: iGaming/betting is the strongest fit, then e-commerce, fintech and banking.
- +Language: posts in Russian or Armenian, or teams that speak them, are fine.
- +Level: middle, senior, lead and management roles are all valid; don't lower the score for a management title.
- +Location: worldwide remote and any job in Armenia score highest; remote open to the region is next.
- Location rules are strict: a job outside Armenia that isn't remote, or that is in a denied country, gets score 0.
- −Penalize junior seniority and a mainly non-PHP stack.
