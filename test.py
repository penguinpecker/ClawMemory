import csv
import json, time, subprocess, sys
from playwright.sync_api import sync_playwright
from pathlib import Path

url = "http://127.0.0.1:4186"
with sync_playwright() as w:
    b = w.chromium.launch(channel="chrome")
    p = b.new_page(viewport={"width": 1440, "height": 1080})
    p.on("pageerror", lambda e: print(e))
    p.goto(url + "/csv")
    p.wait_for_function("document.querySelector('#badge').textContent.length>0")
    assert p.locator("#badge").inner_text() == "0 layouts", "Use a clean test store"

    def shot(i, caption):
        p.evaluate(
            """text=>{let a=document.querySelector('aside')||document.createElement('aside');document.body.append(a);a.style='position:fixed;bottom:0;width:100%;background:#163c32;color:white;text-align:center;font:23px system-ui;padding:22px';a.textContent=text}""",
            caption,
        )
        p.screenshot(path=f"frames/{i}.png")

    def go():
        with p.expect_response("**/run", timeout=90000) as f:
            p.click("#go")
            if len(results) in (0, 2):
                p.screenshot(path=f"frames/wait{len(results)}.png")
        d = f.value.json()
        p.wait_for_function("!document.querySelector('#go').disabled")
        print(str(d)[:420], flush=True)
        return d

    shot(
        0,
        "ClawMemory   /   Can an agent learn a pricing report once and skip inference next time?",
    )
    results = []
    for i, (mode, first, saving) in enumerate(
        [
            ("Learn", "Cove", 3600),
            ("Replay", "Arc", 1800),
            ("Repair", "Arc", 1200),
            ("Replay", "Arc", 1200),
        ]
    ):
        p.locator("nav button").nth(min(i, 2)).click()
        shot(
            2 * i + 1,
            [
                "Start with three vendors. OpenMinion sees the headers only.",
                "Different vendors, same layout. Can we reuse the mapping?",
                "The headers changed and the prices switched places.",
                "Run the repaired layout again.",
            ][i],
        )
        d = go()
        r = d["runs"][0]
        assert (
            r["mode"] == mode
            and r["report"][0]["name"] == first
            and r["report"][0]["savings"] == saving
        )
        assert (r["calls"] > 0) == (mode != "Replay") and (r["tokens"] > 0) == (
            mode != "Replay"
        )
        assert p.locator("#report td").first.inner_text() == first
        results.append(r)
        shot(
            2 * i + 2,
            [
                "Qwen mapped three columns. The app checked the fields and ranked annual costs.",
                "Zero model calls. Arc now wins at $210 per year, saving $18.",
                "A second mapping passed verification. The first is still available.",
                "Both layouts are saved. Replay recalculates every row locally.",
            ][i],
        )
        p.reload()
        p.wait_for_selector("#report td")
    with p.expect_download() as download:
        p.click("#save")
    assert list(csv.reader(download.value.path().read_text().splitlines()))[1] == [
        "Arc",
        "19",
        "216",
        "12",
    ]
    p.locator("textarea").fill("Product,Per month,Per year\nBad,12,invalid")
    assert "error" in go()
    assert p.request.get(url + "/state").json() == d
    shot(9, "An invalid price is rejected. The last verified report stays intact.")
    Path("evidence.json").write_text(json.dumps(results, indent=2))
    p.set_viewport_size({"width": 390, "height": 844})
    assert p.evaluate("document.documentElement.scrollWidth<=390")
    b.close()
