"""Tests for lead enrichment.

Fully offline: the HTML fetcher is injected, so no network is needed. We check the
detectors, the graceful handling of a missing domain, and resilience to fetch errors.
"""

from agent.enrich import enrich
from agent.schemas import Lead

_FIXTURE_HTML = """
<html><head><title>Acme — SaaS platform</title></head>
<body>
  <script>var tracking = 1;</script>
  <p>We are hiring! Join our team.</p>
  <p>We just raised our Series B. We just launched a new release.</p>
  <p>Our SaaS platform and API power a team of 250 employees,
     with a dashboard and deep integration support.</p>
  <div class="wp-content">theme</div>
  <script src="https://js.stripe.com/v3"></script>
</body></html>
"""


def test_enrich_detects_fields_from_html():
    lead = Lead(full_name="Jane Doe", company="Acme", domain="acme.com")
    enriched = enrich(lead, fetch_html=lambda _domain: _FIXTURE_HTML)

    assert enriched.industry == "B2B SaaS"
    assert enriched.employee_count == 250
    assert "WordPress" in enriched.tech_stack
    assert "Stripe" in enriched.tech_stack
    assert set(enriched.signals) == {"hiring", "fundraising", "product launch"}
    # Base lead fields are preserved.
    assert enriched.company == "Acme"
    assert enriched.full_name == "Jane Doe"


def test_enrich_without_domain_skips_fetch():
    called = {"fetched": False}

    def _fetch(_domain: str) -> str:
        called["fetched"] = True
        return _FIXTURE_HTML

    lead = Lead(full_name="Jane Doe", company="Acme")  # no domain
    enriched = enrich(lead, fetch_html=_fetch)

    assert called["fetched"] is False
    assert enriched.industry is None
    assert enriched.employee_count is None
    assert enriched.tech_stack == []
    assert enriched.signals == []


def test_enrich_survives_fetch_error():
    def _boom(_domain: str) -> str:
        raise RuntimeError("network down")

    lead = Lead(full_name="Jane Doe", company="Acme", domain="acme.com")
    enriched = enrich(lead, fetch_html=_boom)  # must not raise

    assert enriched.tech_stack == []
    assert enriched.signals == []
    assert enriched.company == "Acme"
