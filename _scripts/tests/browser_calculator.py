"""Offline interaction test run by just check-built calculator.

uv run --locked --project _scripts --group browser pytest _scripts/tests/browser_calculator.py
"""

from playwright.sync_api import sync_playwright

from blog.ranking.calculator import render_calculator
from blog.ranking.reviews import Review


def test_placement_between_books_and_beyond_the_ends(tmp_path):
    books = [
        (Review(tmp_path / name, name, tier, None), tier)
        for name, tier in [("One", 5), ("Two", 5), ("Three", 4), ("Four", 4), ("Five", 4)]
    ]
    page = tmp_path / "place a book.html"
    page.write_text(render_calculator(books, tmp_path), encoding="utf-8")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        tab = browser.new_page(offline=True)
        tab.goto(page.as_uri())
        rows = tab.get_by_role("listitem")
        result = tab.locator("output")

        def compare(title, decision):
            rows.filter(has_text=title).get_by_role("button", name=decision).click()

        compare("Four", "Beats")
        compare("Two", "Loses to")
        # A tie goes after the existing book at that score.
        assert "Position #4 · Elo 1200" in result.inner_text()
        assert "4★ tier" in result.inner_text()
        assert "After Three" in result.inner_text()
        assert "Before Four" in result.inner_text()
        compare("One", "Beats")
        assert "Conflicting" in result.inner_text()
        compare("One", "Beats")
        assert "Position #4" in result.inner_text()
        tab.get_by_role("button", name="Reset comparisons").click()
        assert "Position" not in result.inner_text()
        compare("Two", "Loses to")
        assert "Position #3" in result.inner_text()
        assert "Between 5★ and 4★" in result.inner_text()
        assert "After Two" in result.inner_text()
        assert "Before Three" in result.inner_text()
        compare("Two", "Loses to")
        compare("Five", "Loses to")
        assert "Position #6 · Elo 1176" in result.inner_text()
        tab.get_by_role("button", name="Reset comparisons").click()
        compare("One", "Beats")
        assert "Position #1 · Elo 1224" in result.inner_text()
        tab.get_by_text("Elo settings").click()
        tab.get_by_label("Step").fill("10")
        assert "Position #1 · Elo 1230" in result.inner_text()
        browser.close()
