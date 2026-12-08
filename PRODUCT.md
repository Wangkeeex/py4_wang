# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

The primary user is the course lecturer grading Lab 4 ("Web Programming", Python in Industrial Environment). The lecturer opens the deployed URL and checks each requirement in turn: the list, adding, editing and deleting a task, the search and filter, the detail page, error pages and, in later stages, the JSON API and accounts. The student who built it uses the same screens to demo the work. Confirmed with the user on 7 Dec 2026.

## Product Purpose

A small Kanban board for personal tasks. Tasks sit in three columns (To do, In progress, Done) and carry a priority and an optional due date. Success means a grader can find and try every required feature within seconds, and the board reads as a finished, well-made product rather than a course template.

## Operating Context

- Desktop browser first, usually on a laptop during grading; it must also work on a phone.
- The board starts with seven demo tasks about building this lab, so it is never empty on first visit.
- Light and dark mode follow the operating system.

## Capabilities and Constraints

- FastAPI with server-rendered Jinja2 pages, SQLite, plain CSS and a few lines of JavaScript. No front-end framework and no build step.
- Pages: board with search and priority filter, new task, task detail, edit task, delete with confirmation, move between columns, and 404/405 error pages.
- Later stages add boards with lanes (one-to-many), a JSON API under /api, deployment on Render, and accounts with per-user data.
- Course rules: PEP 8, no debug output, no commented-out code, secrets only from environment variables.
- The interface language is English.

## Evidence on Hand

- Demo data: seven course-themed tasks in `app/seed.py`. They are illustrative, not real usage data.
- Figtree (SIL OFL) and Permanent Marker (Apache 2.0), self-hosted in `app/static/fonts`.
- No logos, users, testimonials or metrics exist; none may be invented.

## Product Principles

1. Every required feature is visible and reachable from the board without hunting.
2. Read at a glance: status, priority and due date are clear without opening a task.
3. Calm, not empty: the board shows a full day's work on one screen with no decoration that carries no meaning.
4. Every state is designed: empty columns, no search results, form errors and missing pages.

## Accessibility & Inclusion

- Text is never small: body text at least 15px, metadata at least 13px, and contrast meets WCAG AA in both themes.
- Every action works by keyboard, with a visible focus ring.
- Colour is never the only signal: priority and due state always carry a text label.
