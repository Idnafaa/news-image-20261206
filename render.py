"""Render this folder's index.html into entry.png (1024x1024, under 1 MiB).

A throwaway local HTTP server serves the folder; Playwright Chromium (from
~/.cache/ms-playwright) screenshots the fixed 1024x1024 page; Pillow
re-encodes the shot as an optimised PNG. The page content is static and the
viewport fixed, so a second render produces the same bytes.
"""

import glob
import os
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
PORT = 8941
SHOT = os.path.join(BASE, "_shot.png")
OUT = os.path.join(BASE, "entry.png")


def chromium_binary() -> str:
    found = sorted(glob.glob(os.path.expanduser(
        "~/.cache/ms-playwright/chromium-*/chrome-linux/chrome")))
    if not found:
        raise SystemExit("no chromium under ~/.cache/ms-playwright")
    return found[-1]


def main() -> int:
    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"],
        cwd=BASE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(
                    f"http://127.0.0.1:{PORT}/index.html", timeout=1)
                break
            except Exception:
                time.sleep(0.2)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=chromium_binary())
            page = browser.new_page(viewport={"width": 1024, "height": 1024})
            page.goto(f"http://127.0.0.1:{PORT}/index.html")
            page.wait_for_timeout(600)
            page.screenshot(path=SHOT)
            browser.close()
    finally:
        server.terminate()

    from PIL import Image
    img = Image.open(SHOT).convert("RGB")
    assert img.size == (1024, 1024), img.size
    img.save(OUT, optimize=True)
    os.remove(SHOT)
    print("entry.png bytes:", os.path.getsize(OUT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
