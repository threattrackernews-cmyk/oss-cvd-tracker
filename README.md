# OSS 30-Day CVD Tracker

**A free, MIT-licensed countdown board, Maintainer SOS intake, and community stopgap-mitigation hub for open-source projects facing accelerated 30-day AI-era vulnerability disclosure clocks.**

[![License: MIT](https://img.shields.io/badge/License-MIT-00B8D9.svg)](./LICENSE)
[![Dependencies: Zero](https://img.shields.io/badge/Dependencies-0%20(Python%20stdlib)-10B981.svg)](#local-usage)
[![Effective Date: Jan 1, 2027](https://img.shields.io/badge/30--Day%20CVD%20Start-Jan%201%2C%202027-F59E0B.svg)](#why-this-exists)

---

## Why This Exists

Starting **January 1, 2027**, major AI-assisted vulnerability discovery programs are compressing Coordinated Vulnerability Disclosure (CVD) deadlines from the traditional 90-day window down to:

* **30 days** for High & Critical vulnerabilities
* **45 days** for Medium & Low vulnerabilities
* **15 days** before third-party coordinator escalation on unanswered reports
* **7 days** for vulnerabilities under active exploitation

Volunteer open-source maintainers keep critical internet infrastructure running with limited time and budgets. When an AI-generated report starts a 30-day clock, maintainers shouldn't have to triage, reproduce, patch, and write temporary detections completely alone.

**OSS 30-Day CVD Tracker** provides:
1. **Live Static Countdown Dashboard (`docs/index.html`):** Zero-server, GitHub Pages-hosted board tracking deadlines, escalation clocks, and triage status (`SOS Needed`, `Triage Claimed`, `Mitigation Live`, `Patched`).
2. **Maintainer SOS Intake:** Structured GitHub Issue template so maintainers can safely ask vetted volunteers for reproduction help, patch review, or temporary detection/WAF rules—**without ever publishing sensitive unpatched exploit details publicly**.
3. **OSI-Clean Stopgap Mitigations (`mitigations/`):** MIT-licensed Sigma, YARA, and reverse-proxy/WAF templates defenders can deploy immediately while a clean upstream patch is being tested.

> **Strict Responsible Disclosure Rule:** **NEVER** post unpatched exploit payloads, private PoCs, or embargoed technical details in public issues, PRs, or `data/disclosures.json`. Public tracker entries record **only** non-sensitive coordination metadata (project name, severity tier, disclosure clock dates, help requested, and safe compensating controls once authorized by the maintainer).

---

## Companion Projects
* **[ThreatTracker CrawlFence](https://github.com/threattrackernews-cmyk/threattracker-crawlfence)** *(MIT — Work Track)* — Zero-dependency AI crawler auditing, polite HTTP 402/403/429 controls, SHA-256 receipts, and isolated `nftables`.
* **[Open Defense Bench](https://github.com/threattrackernews-cmyk/open-defense-bench)** *(MITNC-1.0 — Standalone Research Track)* — Local open-weight AI benchmarks for DFIR, Sigma/YARA authoring, and CVD patch triage.

---

## Local Usage & Verification

Pure Python 3.10+ standard library. Zero `pip` or `npm` packages required.

```bash
# 1. Validate data/disclosures.json, compute live countdowns, and build docs/data/computed.json + STATUS_BOARD.md
python3 scripts/validate_and_build.py

# 2. Run the automated unit test suite
python3 -m unittest discover -s tests -v

# 3. Preview the static dashboard locally
python3 -m http.server 8080 --directory docs
```

### Deploying Free on GitHub Pages
1. Push this repo to GitHub.
2. Go to **Settings → Pages → Build and deployment → Source: GitHub Actions** (or **Deploy from a branch → `main` / `/docs`**).
3. The included [`.github/workflows/update-board.yml`](./.github/workflows/update-board.yml) validates every PR and refreshes countdowns automatically every day at `06:00 UTC`.

> **Before going live:** Replace the clearly marked `is_example: true` demo records in `data/disclosures.json` with real maintainer-submitted entries (or run `python3 scripts/validate_and_build.py --strip-examples` once live tickets arrive).
