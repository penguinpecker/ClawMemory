from playwright.sync_api import sync_playwright
import csv

url = "https://clawmemory.penguinpecker1.workers.dev"
with sync_playwright() as w:
    b = w.chromium.launch(channel="chrome")
    p = b.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    print(p.goto(url).status, p.title(), flush=True)
    p.set_default_timeout(55000)

    def download(btn):
        with p.expect_download() as ev:
            p.click(btn)
        data = list(csv.reader(ev.value.path().read_text().splitlines()))
        assert len(data) == 4
        print(data[1], flush=True)

    for i, calls in enumerate([3, 0, 1, 0]):
        if i == 2:
            p.check("#drift")
        with p.expect_response("**/web") as f:
            p.click("#start")
        data = f.value.json()
        print(data, flush=True)
        p.wait_for_function("!document.querySelector('#start').disabled")
        assert "rows" in data and p.locator("#calls").inner_text() == str(calls)
        assert {x["name"]: x["plan"] for x in data["rows"]} == {
            "Resend": "Pro",
            "Loops": "Growth",
            "Postmark": "Basic",
        }
        assert p.locator("#rows tr").count() == 3
        if i == 0:
            p.reload()
    download("#export")
    fresh = b.new_page(viewport={"width": 390, "height": 844})
    fresh.goto(url)
    assert fresh.locator("#rows tr").count() == 0 and fresh.evaluate(
        "document.documentElement.scrollWidth<=390"
    )
    p.on("dialog", lambda d: d.accept())
    p.click("#clear")
    assert p.locator("#rows tr").count() == 0
    p.click('a[href="/csv"]')
    p.wait_for_function(
        "document.querySelector('#status').textContent==='No skill saved'"
    )
    for i, mode in enumerate(["Learn", "Replay", "Repair", "Replay"]):
        p.locator("nav button").nth(min(i, 2)).click()
        p.click("#go")
        p.wait_for_function("!document.querySelector('#go').disabled")
        print(
            p.locator("#status").inner_text(),
            p.locator("#error").inner_text(),
            flush=True,
        )
        assert (
            mode in p.locator("#status").inner_text()
            and p.locator("#report tr").count() == 3
        )
    download("#save")
    p.fill("textarea", "Product,Per month,Per year\nBad,1,wrong")
    p.click("#go")
    p.wait_for_selector("#error:not(:empty)")
    assert p.locator("#history tr").count() == 4
    p.click("#reset")
    assert p.locator("#report tr").count() == 0
    assert not errors, errors
    print("PASS", flush=True)
    b.close()
