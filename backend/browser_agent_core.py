"""Phase 3 browser foundation: isolated, read-only public web browsing."""
from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import urljoin, urlsplit

MAX_URL_LENGTH = 2048
MAX_QUERY_LENGTH = 300
MAX_PAGE_TEXT = 12000
MAX_LINKS = 30
TIMEOUT_MS = 15000


class BrowserAgentError(ValueError):
    pass


def _host_is_public(host: str) -> bool:
    if not host or host in {"localhost", "localhost.localdomain"} or host.endswith(".localhost"):
        return False
    try:
        addresses = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            addresses = [ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host, None)]
        except (OSError, ValueError):
            return False
    return bool(addresses) and all(address.is_global for address in addresses)


def validate_public_https_url(url: object) -> str:
    if not isinstance(url, str) or not url or len(url) > MAX_URL_LENGTH:
        raise BrowserAgentError("URL must be a non-empty string up to 2048 characters.")
    parsed = urlsplit(url.strip())
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise BrowserAgentError("Only public HTTPS URLs are supported.")
    if parsed.username or parsed.password:
        raise BrowserAgentError("URLs containing credentials are blocked.")
    host = parsed.hostname.lower().rstrip(".")
    if not _host_is_public(host):
        raise BrowserAgentError("Private, local, or non-public destinations are blocked.")
    return url.strip()


def validate_query(query: object) -> str:
    if not isinstance(query, str):
        raise BrowserAgentError("Search query must be text.")
    query = query.strip()
    if not query or len(query) > MAX_QUERY_LENGTH or any(ord(c) < 32 for c in query):
        raise BrowserAgentError("Search query must contain 1–300 printable characters.")
    return query


def _browser():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise BrowserAgentError("Browser engine is not installed. Install browser-agent requirements and Chromium.") from exc
    return sync_playwright


def _blocked_route(route):
    try:
        validate_public_https_url(route.request.url)
        route.continue_()
    except BrowserAgentError:
        route.abort()


def _safe_links(page):
    output = []
    for item in page.locator("a[href]").all()[:250]:
        try:
            href = item.get_attribute("href")
            label = re.sub(r"\\s+", " ", item.inner_text(timeout=800)).strip()
            if not href or not label:
                continue
            target = urljoin(page.url, href)
            try:
                validate_public_https_url(target)
            except BrowserAgentError:
                continue
            output.append({"label": label[:180], "url": target[:MAX_URL_LENGTH]})
            if len(output) >= MAX_LINKS:
                break
        except Exception:
            continue
    return output


def read_public_page(url: object) -> dict:
    safe_url = validate_public_https_url(url)
    with _browser() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(locale="en-US", java_script_enabled=True)
        page = context.new_page()
        page.set_default_timeout(TIMEOUT_MS)
        page.route("**/*", _blocked_route)
        try:
            response = page.goto(safe_url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            final_url = validate_public_https_url(page.url)
            if response and response.status >= 400:
                raise BrowserAgentError(f"Page returned HTTP {response.status}.")
            title = page.title()[:300]
            body = page.locator("body").inner_text(timeout=5000)
            text = re.sub(r"\\s+", " ", body).strip()[:MAX_PAGE_TEXT]
            return {"url": final_url, "title": title, "text": text, "links": _safe_links(page)}
        except BrowserAgentError:
            raise
        except Exception as exc:
            raise BrowserAgentError("Page could not be read safely or timed out.") from exc
        finally:
            context.close()
            browser.close()


def search_public_web(query: object) -> dict:
    clean = validate_query(query)
    # Search engine URL is fixed; the user query is URL-encoded by Playwright's URL builder.
    from urllib.parse import quote_plus
    url = "https://html.duckduckgo.com/html/?q=" + quote_plus(clean)
    page_data = read_public_page(url)
    results = []
    for link in page_data["links"]:
        if "duckduckgo.com" in (urlsplit(link["url"]).hostname or ""):
            continue
        results.append(link)
        if len(results) >= 10:
            break
    return {"query": clean, "results": results, "source": "DuckDuckGo HTML"}
