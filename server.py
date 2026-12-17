import research
import os
import csv, io, json, re, time, traceback
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer
from agent import infer, ROOT

memory = ROOT / os.environ.get("CLAW_STORE", "memory.json")


def state():
    return (
        json.loads(memory.read_text()) if memory.exists() else dict(skills={}, runs=[])
    )


def compare(source):
    start = time.perf_counter()
    rows = list(
        csv.reader(io.StringIO(source.strip()), skipinitialspace=True, strict=True)
    )
    if not 2 <= len(rows) <= 101:
        raise ValueError("Include headers and 1–100 rows.")
    h = rows.pop(0)
    if (
        len(set(h)) != 3
        or len(h) != 3
        or not all(re.fullmatch("[A-Za-z][a-zA-Z _-]{0,31}", k) for k in h)
    ):
        raise ValueError(
            "Use three distinct text headers for vendor, monthly and annual prices."
        )
    if any(len(r) != 3 for r in rows):
        raise ValueError("Each row needs three fields.")
    db = state()
    key = "|".join(sorted(h))
    mapping = db["skills"].get(key)
    mode = "Replay" if mapping else "Repair" if db["skills"] else "Learn"
    stats = {}
    rid = None
    if not mapping:
        result = infer(h)
        mapping = result.output.model_dump()
        stats = result.stats
        rid = result.run_id
    if (
        set(mapping.values()) != set(h)
        or not re.search("month|mo$|monthly", mapping["monthly"], re.I)
        or not re.search("year|annual|yr$", mapping["annual"], re.I)
    ):
        raise ValueError(
            "Could not verify the model mapping. Use clear month and year labels."
        )

    def cents(s):
        if not re.fullmatch(r"\$?\d{1,8}(?:\.\d{1,2})?", s):
            raise ValueError("Enter nonnegative USD amounts with up to two decimals.")
        return int(Decimal(s.strip("$")) * 100)

    report = []
    for row in rows:
        d = dict(zip(h, row))
        name = d[mapping["company"]].strip()
        if not name or name[0] in "=+-@" or any(x["name"] == name for x in report):
            raise ValueError("Use unique, nonempty vendor names.")
        m, y = [cents(d[mapping[k]]) for k in ("monthly", "annual")]
        report.append(dict(name=name, month=m, year=y, savings=12 * m - y))
    report.sort(key=lambda x: x["year"])
    run = dict(
        mode=mode,
        ms=round((time.perf_counter() - start) * 1000, 2),
        calls=stats.get("llm_calls", 0),
        tokens=sum(stats.get(k, 0) for k in ("input_tokens", "output_tokens")),
        id=rid,
        mapping=mapping,
        report=report,
    )
    db["skills"][key] = mapping
    db["runs"] = [run] + db["runs"][:19]
    tmp = memory.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2))
    tmp.replace(memory)
    return db


class Handler(BaseHTTPRequestHandler):
    def reply(self, obj, code=200):
        html = isinstance(obj, bytes)
        self.send_response(code)
        self.send_header(
            "Content-Type",
            ("text/html" if html else "application/json") + "; charset=utf-8",
        )
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(obj if html else json.dumps(obj).encode())

    def do_GET(self):
        if self.path == "/web-state":
            return self.reply(research.read())
        if self.path == "/":
            return self.reply((ROOT / "web.html").read_bytes())
        if self.path == "/logo.svg":
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.end_headers()
            self.wfile.write((ROOT / "assets/logo.svg").read_bytes())
            return
        self.reply(
            state() if self.path == "/state" else (ROOT / "index.html").read_bytes()
        )

    def do_POST(self):
        if (
            self.headers.get("Origin") != "http://127.0.0.1:4186"
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.send_error(403)
        try:
            if self.path == "/web-reset":
                research.store.unlink(missing_ok=True)
                return self.reply(research.read())
            if self.path == "/web":
                size = int(self.headers["Content-Length"])
                if not 0 < size <= 500:
                    return self.send_error(400)
                body = json.loads(self.rfile.read(size))
                return self.reply(
                    research.run(body["names"], body.get("drift") is True)
                )
            if self.path == "/reset":
                memory.unlink(missing_ok=True)
                return self.reply(state())
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 32768:
                raise ValueError("Maximum input is 32 KB.")
            self.reply(compare(json.loads(self.rfile.read(size))))
        except (ValueError, csv.Error) as e:
            self.reply(dict(error=str(e)[:160]), 400)
        except Exception:
            traceback.print_exc()
            self.reply(
                dict(
                    error="OpenMinion could not produce a verified mapping. Check the local model and retry."
                ),
                502,
            )


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 4186), Handler).serve_forever()
