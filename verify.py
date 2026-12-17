import json
from agent import Columns
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
import server, subprocess, os, sys

with TemporaryDirectory(dir=".") as folder:
    server.memory = Path(folder).resolve() / "memory.json"
    sample = "Product,Per month,Per year\nArc,12,120"
    swapped = SimpleNamespace(
        output=Columns(company="Product", monthly="Per year", annual="Per month"),
        stats={},
        run_id="invalid",
    )
    with patch.object(server, "infer", return_value=swapped):
        try:
            server.compare(sample)
        except ValueError:
            pass
        else:
            raise AssertionError("swapped prices accepted")
        assert not server.memory.exists()
    mapping = json.loads(Path("evidence.json").read_text())[0]["mapping"]
    server.memory.write_text(
        json.dumps({"skills": {"Per month|Per year|Product": mapping}, "runs": []})
    )
    subprocess.run(
        [
            sys.executable,
            "-c",
            """import server
def fail(*args):raise AssertionError('Model contacted')
server.infer=fail
r=server.compare('Per year,Product,Per month\\n144.49,New,14.99')['runs'][0]
assert r['mode']=='Replay' and r['report'][0]['savings']==3539
""",
        ],
        env={**os.environ, "CLAW_STORE": str(server.memory)},
        check=True,
    )
print(
    "Swapped mapping rejected. Fresh process replayed reordered columns with inference disabled."
)
