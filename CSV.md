# ClawMemory
Learn one price-sheet layout, compare new vendors offline, then adapt to a changed export. Built for [Cortensor #5](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5). Inspired by [Rote](https://github.com/gorajing/rote)'s verified replay and Observee's run tracing. Original implementation with fictional sample data.

## Run locally
Use Python 3.11, llama.cpp with llama-server, and Chrome for testing. From this folder in terminal one run

```sh
llama-server -hf Qwen/Qwen3-4B-GGUF:Q4_K_M --port 18193 -c 8192 -np 1 --alias local --reasoning off --temp 0 --seed 42
```

The first launch downloads about 2.3 GB. In terminal two run

```sh
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
OPENMINION_HOME="$PWD/.runtime" .venv/bin/openminion config init --provider openai
.venv/bin/python agent.py
.venv/bin/python server.py
```

The init and agent.py steps are one-time setup. The OpenAI adapter points to local llama.cpp with a dummy local credential. Open http://127.0.0.1:4186/csv and run Teach, New data, Drift, then Drift again. Each tab fills the editor. Run comparison executes it. Paste three-column CSV with a vendor and explicit monthly and annual USD amounts, one row per vendor, maximum 100 rows. The annual amount is the entire yearly charge. Negative savings mean monthly billing costs less.

## Building Blocks Tested
OpenMinion 0.1.27 Agent.run receives headers only, tools disabled, isolated session per inference, typed Pydantic output, execution ID and usage stats. ClawMemory owns the mapping store, field checks, integer-cent math and export. A new header set triggers another inference. Reordered columns reuse the mapping. Validation checks exact coverage, period labels and numeric inputs. It cannot verify the truth of supplied prices or detect swapped values under unchanged labels. A new layout after the first is called Repair even if it is a different supplier. This is a scoped workflow, not arbitrary browser automation.

## Reproduce
With a clean app store and server running, use a third terminal. The browser test writes example reports and replaces evidence.json. Use a separate CLAW_STORE=memory.test.json when starting the server to isolate test data. Reset clears that store, not SDK logs under .runtime. Keep both private.
```sh
.venv/bin/python test.py
.venv/bin/python verify.py
.venv/bin/python demo.py
```
The last step needs FFmpeg and assembles a captioned walkthrough from Chrome captures with edited pacing. The recorded evidence contains SDK calls, input plus output token counts and Python processing time before disk persistence, excluding HTTP and rendering. Replay timings are single observations. Report amounts in JSON are cents.

## What We Learned
On macOS with Qwen2.5 Coder 1.5B Q4_K_M and SDK 0.1.27, an untyped Agent with tools disabled asked to match Vendor, Annual USD and Monthly USD to company, monthly and annual sometimes returned a freshness refusal about exact-date finance evidence. Expected a mapping. One observed run was 5c78e02329064812852d4ae210648872. This is model-dependent and the root cause is unconfirmed. A documented extraction-only mode and a distinct diagnostic for freshness refusals would make this easier to investigate. Switching to Qwen3 4B with typed output passed the included scenarios. The SDK call stats also showed three logical model requests per successful new layout, making reuse valuable.
