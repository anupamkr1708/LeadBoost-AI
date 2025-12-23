import os
import json
import re
from typing import Dict, Optional
from playwright.sync_api import sync_playwright


def scrape_with_js(url: str, timeout: int = 25000) -> Optional[Dict]:
    """
    Advanced JS scraper using Playwright.
    Returns structured runtime signals (NOT raw HTML).
    """

    proxy_server = os.getenv("PROXY_SERVER")  # optional

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-infobars",
                ],
            )

            context_args = {
                "user_agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0 Safari/537.36"
                ),
                "viewport": {"width": 1366, "height": 768},
                "locale": "en-US",
                "java_script_enabled": True,
            }

            if proxy_server:
                context_args["proxy"] = {"server": proxy_server}

            context = browser.new_context(**context_args)
            page = context.new_page()

            page.goto(url, timeout=timeout, wait_until="domcontentloaded")

            # Allow React / Next / Vue hydration
            page.wait_for_timeout(4000)

            data = page.evaluate(
                """
                () => {
                    const result = {};

                    result.title = document.title || null;

                    const metaDesc = document.querySelector("meta[name='description']");
                    result.meta_description = metaDesc?.content || null;

                    const ogDesc = document.querySelector("meta[property='og:description']");
                    result.og_description = ogDesc?.content || null;

                    // JSON-LD structured data
                    result.jsonld = Array.from(
                        document.querySelectorAll("script[type='application/ld+json']")
                    ).map(s => {
                        try { return JSON.parse(s.innerText); }
                        catch { return null; }
                    }).filter(Boolean);

                    // Visible text sample
                    result.text_sample = document.body.innerText.slice(0, 8000);

                    // All links (for LinkedIn detection)
                    result.links = Array.from(document.querySelectorAll("a"))
                        .map(a => a.href)
                        .filter(Boolean);

                    return result;
                }
                """
            )

            browser.close()
            return data

    except Exception as e:
        print(f"[JS SCRAPER ERROR] {e}")
        return None
