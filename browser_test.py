from playwright.sync_api import sync_playwright
import csv, json, subprocess
from pathlib import Path

url = "http://127.0.0.1:4186"
with sync_playwright() as w:
    b = w.chromium.launch(channel="chrome")
    size = {"width": 1440, "height": 1060}
    ctx = b.new_context(
        viewport=size, record_video_dir="frames", record_video_size=size
    )
    p = ctx.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto(url)
    p.wait_for_selector("#message:not(:empty)")
    assert not p.request.get(url + "/web-state").json()[
        "runs"
    ], "Use an empty web store"
    p.evaluate(
        """()=>{let a=document.createElement('div');a.id='caption';a.style='position:fixed;bottom:0;left:0;right:0;background:#113e33;color:white;text-align:center;font:22px system-ui;padding:20px';document.body.append(a)}"""
    )

    def caption(text, seconds=3):
        p.locator("#caption").evaluate("(e,t)=>e.textContent=t", text)
        p.wait_for_timeout(seconds * 1000)

    caption(
        "ClawMemory   /   What if we could repeat browser research without repeating model calls?",
        5,
    )
    for i, expected in enumerate(
        [["Learn"] * 3, ["Replay"] * 3, ["Repair", "Replay", "Replay"], ["Replay"] * 3]
    ):
        if i == 2:
            p.check("#drift")
        caption(
            [
                "OpenMinion reads labels near each live price and selects the plan name.",
                "Visit the sites again. Replay the saved locators against fresh page text.",
                "Controlled test • Insert a Featured badge above Resend’s price in the local browser.",
                "Repeat the changed layout. Can we skip inference again?",
            ][i]
        )
        with p.expect_response("**/web", timeout=160000) as response:
            p.click("#start")
        db = response.value.json()
        print(str(db)[:320], flush=True)
        r = db["runs"][0]
        p.wait_for_function("!document.body.classList.contains('busy')")
        assert sorted(x["mode"] for x in r["rows"]) == sorted(expected)
        assert all((x["calls"] == 0) == (x["mode"] == "Replay") for x in r["rows"])
        assert {x["name"]: x["plan"] for x in r["rows"]} == {
            "Resend": "Pro",
            "Postmark": "Basic",
            "Loops": "Growth",
        }
        assert (
            p.locator("#rows tr").count() == 3
            and p.locator("#evidence mark").count() == 3
        )
        caption(
            [
                "Each highlighted label passed verification. Only the locator is reused.",
                "The browser fetched fresh prices. OpenMinion made zero model calls.",
                "Only Resend needed repair. Its plan moved from two lines above the price to three.",
                "All three sites replayed with zero calls. The original and repaired locators are saved.",
            ][i],
            5,
        )
        if i == 1:
            p.screenshot(path="assets/replay.png")
    with p.expect_download() as dl:
        p.click("#export")
    rows = list(csv.DictReader(dl.value.path().read_text().splitlines()))
    assert len(rows) == 3 and all(
        float(x["Monthly USD"]) == y["cents"] / 100 for x, y in zip(rows, r["rows"])
    )
    assert not errors
    caption("Export the report with source links, timestamps and a simulation flag.", 4)
    video = p.video
    ctx.close()
    video.save_as("frames/browser.webm")
    b.close()
    Path("assets/live.json").write_text(json.dumps(db, indent=2))
subprocess.run(
    "ffmpeg -y -loglevel error -i frames/browser.webm -pix_fmt yuv420p -c:v libx264 -movflags +faststart assets/demo.mp4".split(),
    check=True,
)
