import hashlib
from html.parser import HTMLParser

from job_shortlist.models import Posting
from job_shortlist.store import Store


class PageError(Exception):
    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


class _JobHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.capture = None
        self.values = {"title": "", "company": "", "description": ""}

    def handle_starttag(self, tag, attrs):
        ids = dict(attrs).get("id")
        if ids in self.values:
            self.capture = ids

    def handle_endtag(self, tag):
        self.capture = None

    def handle_data(self, data):
        if self.capture:
            self.values[self.capture] += data.strip()


def parse_posting(board: str, url: str, html: str) -> Posting:
    lowered = html.lower()
    if "sign in" in lowered or "bejelentkezés" in lowered:
        raise PageError("login_wall")
    if "captcha" in lowered:
        raise PageError("captcha")
    parser = _JobHTML()
    parser.feed(html)
    title = parser.values["title"].strip()
    if not title:
        raise PageError("changed_form")
    posting_id = hashlib.sha256(url.encode()).hexdigest()[:16]
    return Posting(
        posting_id,
        board,
        url,
        title,
        parser.values["company"].strip(),
        parser.values["description"].strip(),
    )


def collect_html(board: str, url: str, html: str, store: Store) -> Posting:
    posting = parse_posting(board, url, html)
    store.save_posting(posting)
    return posting


def collect_live(board: str, url: str, store: Store) -> Posting:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(url)
        page.pause()
        html = page.content()
        browser.close()
    return collect_html(board, url, html, store)