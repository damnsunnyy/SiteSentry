# Contributing to SiteSentry

## Development setup

Python 3.10 or newer:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest -q
```

## Safety and quality expectations

- Keep URL validation strict: only public HTTP(S) targets are eligible for crawling.
- Respect robots.txt, same-host crawl boundaries, page limits, response-size limits, and request timeouts.
- Never add a feature that scans private networks, localhost, or arbitrary redirect destinations.
- Keep parser and audit rules deterministic and explainable.
- Add tests for malformed HTML, missing metadata, labels, and unsafe network targets.

## Pull requests

Describe the audit behaviour change, tests run, and any impact on crawl scope, network access, or data handling.
