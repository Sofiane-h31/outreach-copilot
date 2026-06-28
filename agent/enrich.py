"""Lead enrichment (Phase 2).

Completes a minimal lead (name + company) with usable data: industry, size,
tech stack, recent signals. The architecture allows two strategies — a paid
enrichment API or light website scraping. This implementation does dependency-free
scraping of the company homepage (stdlib only) and stays resilient: a missing
domain, a network error, or an unparseable page never crashes — it just returns an
`EnrichedLead` with whatever could be found.

To plug in a paid API (Apollo/Clearbit) instead, replace `_default_fetch_html`
with an API call that returns the same dict shape, or pass your own `fetch_html`.
The fetcher is injectable so the whole module is testable offline.
"""

from __future__ import annotations

import re
from typing import Callable, Optional
from urllib.request import Request, urlopen

from agent.schemas import EnrichedLead, Lead

_USER_AGENT = "Mozilla/5.0 (compatible; OutreachCopilot/0.1)"
_TIMEOUT_S = 8
_MAX_BYTES = 500_000

# Substring found in page source -> human-readable tech label.
_TECH_SIGNATURES: dict[str, str] = {
    "shopify": "Shopify",
    "wp-content": "WordPress",
    "hubspot": "HubSpot",
    "js.stripe.com": "Stripe",
    "intercom": "Intercom",
    "salesforce": "Salesforce",
    "segment.com": "Segment",
    "marketo": "Marketo",
    "_next/static": "Next.js",
    "react": "React",
    "vuejs": "Vue.js",
    "webflow": "Webflow",
    "googletagmanager": "Google Tag Manager",
}

# Buying signals, matched against the visible page text.
_SIGNAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "hiring": re.compile(
        r"\b(we're hiring|we are hiring|join our team|open positions|now hiring|careers)\b",
        re.I,
    ),
    "fundraising": re.compile(
        r"\b(series [a-e]\b|raised \$|seed round|funding round|backed by)\b", re.I
    ),
    "product launch": re.compile(
        r"\b(introducing|announcing|now available|just launched|new release)\b", re.I
    ),
}

# Industry guessed from keyword frequency in the page text.
_INDUSTRY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "B2B SaaS": ("saas", "platform", "software", "api", "dashboard", "integration"),
    "Agency": ("agency", "consulting", "studio", "we help brands"),
    "E-commerce": ("shop", "store", "add to cart", "checkout", "ecommerce", "e-commerce"),
    "Fintech": ("fintech", "payments", "banking", "lending", "invoicing"),
    "Healthcare": ("health", "patient", "clinic", "medical"),
}

_EMPLOYEES_RE = re.compile(r"(\d{2,6})\s*\+?\s*employees", re.I)


def _default_fetch_html(domain: str) -> str:
    """Fetch a homepage over HTTPS using the stdlib. Returns raw HTML."""
    url = domain if domain.startswith(("http://", "https://")) else f"https://{domain}"
    req = Request(url, headers={"User-Agent": _USER_AGENT})
    with urlopen(req, timeout=_TIMEOUT_S) as resp:  # noqa: S310 (trusted, user-supplied domain)
        raw = resp.read(_MAX_BYTES)
        charset = resp.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


def _visible_text(html: str) -> str:
    """Strip scripts/styles/tags and collapse whitespace to get readable text."""
    text = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", html, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _detect_tech_stack(html: str) -> list[str]:
    low = html.lower()
    out: list[str] = []
    for needle, label in _TECH_SIGNATURES.items():
        if needle in low and label not in out:
            out.append(label)
    return out


def _detect_signals(text: str) -> list[str]:
    return [name for name, pattern in _SIGNAL_PATTERNS.items() if pattern.search(text)]


def _detect_industry(text: str) -> Optional[str]:
    low = text.lower()
    best, best_hits = None, 0
    for industry, keywords in _INDUSTRY_KEYWORDS.items():
        hits = sum(low.count(kw) for kw in keywords)
        if hits > best_hits:
            best, best_hits = industry, hits
    return best


def _detect_employee_count(text: str) -> Optional[int]:
    match = _EMPLOYEES_RE.search(text)
    return int(match.group(1)) if match else None


def enrich(
    lead: Lead, fetch_html: Optional[Callable[[str], str]] = None
) -> EnrichedLead:
    """Enrich a lead. Never raises on missing data or network failure.

    `fetch_html` is injectable so tests can supply fixture HTML offline.
    """
    fetch = fetch_html or _default_fetch_html
    data: dict = {}

    if lead.domain:
        try:
            html = fetch(lead.domain)
        except Exception:
            # Resilience boundary: enrichment is best-effort, it must not break the pipeline.
            html = ""
        if html:
            text = _visible_text(html)
            data = {
                "industry": _detect_industry(text),
                "employee_count": _detect_employee_count(text),
                "tech_stack": _detect_tech_stack(html),
                "signals": _detect_signals(text),
            }

    return EnrichedLead(
        **lead.model_dump(),
        industry=data.get("industry"),
        employee_count=data.get("employee_count"),
        tech_stack=data.get("tech_stack", []),
        signals=data.get("signals", []),
    )
