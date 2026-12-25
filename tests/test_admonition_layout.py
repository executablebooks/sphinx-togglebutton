"""Browser regression for toggle-button alignment (issue #75).

Run with pytest, playwright (Chromium), sphinx-rtd-theme and furo installed.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as driver:
        options = {}
        executable = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
        if executable:
            options["executable_path"] = executable
        browser = driver.chromium.launch(**options)
        yield browser
        browser.close()


@pytest.fixture(scope="module", params=["sphinx_rtd_theme", "furo", "alabaster"])
def page_url(request, tmp_path_factory):
    theme = request.param
    pytest.importorskip(theme)
    root = tmp_path_factory.mktemp(theme)
    source = root / "source"
    source.mkdir()
    (source / "conf.py").write_text(
        "extensions = ['sphinx_togglebutton']\n"
        "project = 'Toggle fixture'\n"
        f"html_theme = {theme!r}\n",
        encoding="utf-8",
    )
    (source / "index.rst").write_text(
        "Fixture\n=======\n\n"
        ".. note::\n   :class: dropdown\n\n   A hidden note.\n\n"
        ".. warning::\n   :class: dropdown toggle-shown\n\n   A shown warning.\n\n"
        ".. toggle::\n\n   A details element.\n",
        encoding="utf-8",
    )
    output = root / "html"
    repo = Path(__file__).resolve().parents[1]
    env = {
        **os.environ,
        "PYTHONPATH": str(repo) + os.pathsep + os.environ.get("PYTHONPATH", ""),
    }
    subprocess.run(
        [sys.executable, "-m", "sphinx", "-W", "-b", "html", str(source), str(output)],
        check=True,
        env=env,
    )
    return (output / "index.html").as_uri()


@pytest.mark.parametrize("width", [1280, 800, 500])
@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_admonition_button_stays_within_title(browser, page_url, width, scheme):
    context = browser.new_context(
        viewport={"width": width, "height": 800}, color_scheme=scheme, offline=True
    )
    context.route(
        "**/*",
        lambda route: route.continue_()
        if route.request.url.startswith("file:")
        else route.abort(),
    )
    try:
        page = context.new_page()
        page.goto(page_url)
        for kind in ("note", "warning"):
            title = page.locator(f".admonition.{kind} .admonition-title")
            button = title.locator("button.toggle-button")
            playwright.expect(button).to_be_visible()
            title_box = title.bounding_box()
            button_box = button.bounding_box()
            assert button_box["y"] >= title_box["y"] - 1
            assert button_box["y"] + button_box["height"] <= (
                title_box["y"] + title_box["height"] + 1
            )
            assert button.evaluate("(b) => getComputedStyle(b).color") == title.evaluate(
                "(t) => getComputedStyle(t).color"
            )
            assert button.evaluate(
                "(b) => getComputedStyle(b, '::before').content !== 'none'"
            ) == (width >= 768)
            # Keep the existing reveal interaction, including keyboard use.
            was_hidden = title.evaluate(
                "(t) => t.parentElement.classList.contains('toggle-hidden')"
            )
            button.focus()
            button.press("Enter")
            playwright.expect(button).to_have_attribute(
                "aria-expanded", "true" if was_hidden else "false"
            )
        page.locator("details.toggle-details summary").click()
        playwright.expect(page.locator("details.toggle-details")).to_have_attribute(
            "open", ""
        )
    finally:
        context.close()
