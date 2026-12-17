from pathlib import Path
import shutil

out = Path("public")
out.mkdir(exist_ok=True)
shutil.copy("../assets/logo.svg", out)
shutil.copy("client.js", out)
shutil.copy("node_modules/papaparse/papaparse.min.js", out)
w = (
    Path("../web.html")
    .read_text()
    .replace("OpenMinion · Qwen3 4B", "Cloudflare Workers AI")
    .replace(
        "Chrome · OpenMinion 0.1.27 · Local inference",
        "Cloudflare Browser Run · Workers AI",
    )
    .replace(" in Chrome", " in Chromium")
    .replace("<script>", '<script src="/client.js"></script><script>')
)
w = (
    w[: w.index(" try{let d=")]
    + ' try{let d=await webRun(clear,names,$("drift").checked)\n '
    + w[w.index("if(d.error)") :]
)
w = w.replace(
    "fetch('/web-state').then(r=>r.json()).then(show)", "show(loadStore('web'))"
)
(out / "index.html").write_text(w)
c = (
    Path("../index.html")
    .read_text()
    .replace("OPENMINION 0.1.27　 /　 LOCAL QWEN3 4B", "CLOUDFLARE WORKERS AI")
    .replace("the local model", "Cloudflare Workers AI")
    .replace("OpenMinion", "Workers AI")
    .replace("r.id?'SDK '+r.id.slice(0,10)", "r.calls?'Workers AI'")
    .replace(
        "<script>",
        '<script src="/papaparse.min.js"></script><script src="/client.js"></script><script>',
    )
)
c = (
    c[: c.index(" try{let d=")]
    + " try{let d=await csvRun(path,input.value)\n "
    + c[c.index("if(d.error)") :]
)
c = c.replace("fetch('/state').then(r=>r.json()).then(show)", "show(loadStore('csv'))")
c = (
    c.replace(
        "Only column names go to Cloudflare Workers AI.",
        "CSV data stays in this browser.",
    )
    .replace("CLOUDFLARE WORKERS AI", "BROWSER CSV LAB")
    .replace(
        "Learn a column mapping with Workers AI", "Match column labels in your browser"
    )
)
(out / "csv.html").write_text(c)
