from playwright.sync_api import sync_playwright
from pathlib import Path
import json

path = Path("dist/paris/compare.html").resolve()
tests = []
with sync_playwright() as p:
    b = p.chromium.launch(
        headless=True,
        executable_path="/usr/bin/chromium",
        args=["--disable-dev-shm-usage", "--disable-gpu"],
    )
    for w, h in [(1440, 850), (393, 851)]:
        t = b.new_page(viewport={"width": w, "height": h})
        errors = []
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.goto(path.as_uri(), wait_until="load")
        assert t.locator("#" + ("pair" if w > 890 else "split")).is_visible()
        for name in ["single", "pair", "split"]:
            t.locator('button[data-show="' + name + '"]').click()
            assert t.locator("#" + name).is_visible() and t.evaluate(
                "document.body.scrollWidth<=window.innerWidth"
            )
        t.locator("#curtain").focus()
        t.keyboard.press("End")
        assert t.locator("#curtain").input_value() == "100"
        t.keyboard.press("Home")
        assert t.locator("#curtain").input_value() == "0"
        t.locator("#curtain").click(
            position={"x": int(t.locator("#curtain").bounding_box()["width"] * 0.64), "y": 84}
        )
        split = float(t.locator("#curtain").input_value())
        assert 61 < split < 67
        assert t.evaluate(
            "Array.from(document.images).every(x=>x.naturalWidth===1045 && x.complete)"
        )
        if w > 890:
            t.locator('button[data-show="pair"]').click()
        assert not errors, errors
        tests.append({"width": w, "height": h, "slider_percent": split, "page_errors": errors})
        t.screenshot(path=f"runs/paris/web-{w}.png", full_page=True)
        t.close()
    b.close()
Path("evidence/paris/comparison-ui.json").write_text(json.dumps(tests, indent=2) + "\n")
print(tests)
