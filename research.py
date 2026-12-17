"""Read public pricing cards and compile a verified relative locator."""

import re, json, uuid, time, os
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
from agent import Agent, BaseModel, config, ROOT

SOURCES = {
    "Resend": ("resend.com", {"Pro", "Scale"}),
    "Postmark": ("postmarkapp.com", {"Basic", "Pro", "Platform"}),
    "Loops": ("loops.so", {"Growth"}),
}
store = ROOT / os.environ.get("WEB_STORE", "web-memory.json")


class Locator(BaseModel):
    plan: str


def learn(options):
    with Agent(
        output_type=Locator,
        config_path=str(config),
        session_id="web-" + uuid.uuid4().hex,
        instructions="Extract the subscription tier name. Respond only with JSON with one key plan. Never call tools.",
        tools=[],
    ) as a:
        return a.run(
            "Choose the plan name from these labels immediately before a price. Ignore marketing badges such as Recommended or Popular. Copy one label exactly. Labels: "
            + json.dumps(options),
            timeout_seconds=45,
        )


def read():
    return (
        json.loads(store.read_text()) if store.exists() else {"skills": {}, "runs": []}
    )


def extract(lines):
    flat = "\n".join(lines)
    cards = []
    for m in re.finditer(r"(?m)^\$([\d,]+(?:\.\d{1,2})?)\s*/\s*mo(?:nth)?\s*$", flat):
        amount = int(Decimal(m[1].replace(",", "")) * 100)
        if amount:
            cards.append((flat[: m.start()].strip().splitlines()[-3:], amount))
    return cards


def run(names, drift=False):
    if (
        not isinstance(names, list)
        or not names
        or len(names) > 3
        or any(n not in SOURCES for n in names)
        or len(set(names)) != len(names)
    ):
        raise ValueError("Select distinct supported vendors.")
    db = read()
    start = time.perf_counter()
    report = []
    with sync_playwright() as w:
        b = w.chromium.launch(channel="chrome")
        for name in names:
            host, known = SOURCES[name]
            url = "https://" + host + "/pricing"
            p = b.new_page(locale="en-US")
            response = p.goto(url, wait_until="domcontentloaded", timeout=30000)
            if not response.ok or not p.url.startswith(url):
                raise ValueError(name + " unavailable")
            p.wait_for_timeout(1600)
            if drift and name == "Resend":
                p.evaluate(
                    """()=>{for(const el of document.querySelectorAll('body *'))if(!el.children.length&&el.innerText?.trim()==='Recommended')el.insertAdjacentHTML('afterend','<div>Featured</div>')}"""
                )
            lines = [
                s.strip()
                for s in p.locator("body").inner_text().splitlines()
                if s.strip()
            ]
            cards = extract(lines)
            print(name, cards[:4], flush=True)
            if not cards:
                raise ValueError("No monthly cards at " + name)
            labels, amount = cards[0]
            if drift and name == "Resend" and "Featured" not in labels:
                raise ValueError("Layout simulation did not apply.")
            p.close()
            rules = db["skills"].setdefault(name, [])

            def valid(k):
                return all(
                    len(opts) >= k and opts[-k] in known
                    for opts, _ in cards[: 2 if name != "Loops" else 1]
                )

            offset = next((k for k in rules if valid(k)), None)
            mode = "Replay"
            stats = {}
            rid = None
            if not offset:
                mode = "Repair" if rules else "Learn"
                res = learn(labels)
                stats = res.stats
                rid = res.run_id
                plan = res.output.plan.strip()
                if plan not in labels:
                    raise ValueError(name + " mapping failed verification")
                offset = len(labels) - labels.index(plan)
                if not valid(offset):
                    raise ValueError(name + " plan mismatch. No changes saved.")
                rules.append(offset)
            report.append(
                dict(
                    name=name,
                    source=url,
                    plan=labels[-offset],
                    cents=amount,
                    mode=mode,
                    offset=offset,
                    labels=labels,
                    id=rid,
                    calls=stats.get("llm_calls", 0),
                    tokens=sum(
                        stats.get(k, 0) for k in ["input_tokens", "output_tokens"]
                    ),
                )
            )
        b.close()
    item = dict(
        at=datetime.now(timezone.utc).isoformat(),
        simulated=drift,
        seconds=round(time.perf_counter() - start, 2),
        rows=sorted(report, key=lambda r: r["cents"]),
    )
    db["runs"] = [item] + db["runs"][:11]
    tmp = store.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2))
    tmp.replace(store)
    return db
