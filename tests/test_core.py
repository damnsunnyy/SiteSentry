import socket

import pytest

from sitesentry.parser import PageParser
from sitesentry.rules import audit_page, score_findings
from sitesentry.safety import UnsafeTarget, validate_public_url


def dns_result(ip):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443))]


def test_public_url_accepts_public_http_target(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: dns_result("93.184.216.34"))
    assert validate_public_url("https://example.com/docs") == "https://example.com/docs"


@pytest.mark.parametrize("url", [
    "file:///etc/passwd",
    "http://localhost/admin",
    "http://service.local/status",
    "http://127.0.0.1/",
    "http://10.0.0.8/",
    "http://192.168.1.10/",
    "http://user:secret@example.com/",
])
def test_public_url_rejects_local_or_credential_targets(url):
    with pytest.raises(UnsafeTarget):
        validate_public_url(url)


def test_public_url_rejects_domain_with_any_private_dns_answer(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: dns_result("93.184.216.34") + dns_result("10.0.0.8"))
    with pytest.raises(UnsafeTarget, match="reserved IP"):
        validate_public_url("https://mixed.example")


def test_parser_extracts_metadata_headings_links_and_images():
    parser = PageParser("https://example.com/start")
    parser.feed("""
      <html lang="en"><head>
        <title>Example documentation</title>
        <meta name="description" content="A useful description for this page.">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <link rel="canonical" href="/docs">
      </head><body>
        <main><h1>Getting started</h1><h2>Install</h2>
        <img src="/diagram.png" alt="System diagram">
        <a href="/guide">Read the guide</a></main>
      </body></html>
    """)
    parser.close()
    parser.finish()

    assert parser.language == "en"
    assert parser.title == "Example documentation"
    assert parser.description.startswith("A useful description")
    assert parser.viewport is True
    assert parser.canonical == "https://example.com/docs"
    assert parser.headings == [(1, "Getting started"), (2, "Install")]
    assert parser.images[0]["src"] == "https://example.com/diagram.png"
    assert parser.links[0]["href"] == "https://example.com/guide"


def test_parser_resolves_label_that_appears_after_control():
    parser = PageParser("https://example.com/form")
    parser.feed('<form><input id="email" name="email"><label for="email">Email address</label></form>')
    parser.close()
    parser.finish()

    assert parser.forms[0]["fields"][0]["labelled"] is True


def test_parser_recognizes_empty_alt_as_decorative():
    parser = PageParser("https://example.com")
    parser.feed('<img src="/ornament.svg" alt="">')
    parser.close()
    parser.finish()

    assert parser.images[0]["decorative"] is True


def test_audit_page_reports_missing_accessibility_and_metadata():
    parser = PageParser("https://example.com")
    parser.feed('<html><body><img src="/hero.jpg"><form><input id="email"></form></body></html>')
    parser.close()
    parser.finish()
    findings = audit_page({"url": "https://example.com", "status": 200, "error": "", "parser": parser})
    rules = {finding.rule for finding in findings}

    assert "html.lang" in rules
    assert "seo.title.missing" in rules
    assert "content.h1.missing" in rules
    assert "a11y.image.alt" in rules
    assert "a11y.form.label" in rules


def test_audit_page_handles_failed_http_response_without_parser():
    findings = audit_page({"url": "https://example.com", "status": 503, "error": "Unavailable", "parser": None})

    assert len(findings) == 1
    assert findings[0].severity == "critical"
    assert score_findings(findings) == 82


def test_score_findings_never_exceeds_bounds():
    assert score_findings([]) == 100
    assert score_findings([type("Finding", (), {"severity": "critical"})() for _ in range(10)]) == 0


@pytest.mark.parametrize("url", [
    "https://example.com:99999/",
    "https://example.com:not-a-port/",
    "https://example.com/\nheader-injection",
    "",
    None,
])
def test_public_url_rejects_malformed_url_values(url):
    with pytest.raises(UnsafeTarget):
        validate_public_url(url)


def test_public_url_accepts_explicit_valid_port(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: dns_result("93.184.216.34"))
    assert validate_public_url("https://example.com:8443/docs") == "https://example.com:8443/docs"
