import json, os, pathlib, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ["OPENMINION_HOME"] = str(ROOT / ".runtime")
os.environ["CLAW_LOCAL"] = "local"
from openminion import Agent
from pydantic import BaseModel


class Columns(BaseModel):
    company: str
    monthly: str
    annual: str


config = ROOT / ".runtime/.openminion/agents.json"


def infer(headers):
    with Agent(
        output_type=Columns,
        config_path=str(config),
        session_id="price-" + uuid.uuid4().hex,
        instructions="Return only JSON. You are a column matching engine. Never call tools.",
        tools=[],
    ) as a:
        result = a.run(
            "Match CSV headers to company, monthly, annual. Copy exact header strings. Return a JSON object with keys company, monthly, annual. Monthly means per month. Annual means per year. Input column names: "
            + json.dumps(headers),
            timeout_seconds=45,
        )
        return result


if __name__ == "__main__":
    d = json.loads(config.read_text())
    d["providers"]["openai"].update(
        base_url="http://127.0.0.1:18193/v1",
        api_key_env="CLAW_LOCAL",
        model="local",
        temperature=0,
        max_tokens=512,
    )
    config.write_text(json.dumps(d))
