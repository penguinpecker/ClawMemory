<p align="center"><img src="assets/logo.svg" width="88" alt="ClawMemory logo"></p>
<h1 align="center">ClawMemory</h1>
<p align="center"><strong>Remember how to find a price. Read the price again every time.</strong></p>
<p align="center"><a href="https://raw.githubusercontent.com/penguinpecker/ClawMemory/main/assets/demo.mp4">Watch the 99-second demo</a> · <a href="assets/live.json">Inspect the run evidence</a> · <a href="CSV.md">Try the CSV lab</a></p>

A team choosing a transactional email provider can check [Resend](https://resend.com/pricing), [Postmark](https://postmarkapp.com/pricing) and [Loops](https://loops.so/pricing) in one run. ClawMemory opens each site in Chrome, finds the first paid monthly card and records which label belongs to its price. The next check reads fresh prices without sending the same task back to the model. If verification fails, only the affected site needs another inference.

Built for [Cortensor Hackathon #5](https://docs.cortensor.network/community-and-ecosystem/hackathon/hackathon-5) with the [OpenMinion Python SDK](https://github.com/openminion/openminion). Inspired by [Rote](https://github.com/gorajing/rote)'s verified replay loop and [Observee](https://devpost.com/software/observee-nip2y8)'s execution tracing.

![Three verified plan labels, source links and a zero-call replay](assets/replay.png)

## Recorded experiment

One Chrome session on December 17, 2026. Times include browser startup, navigation, verification and any inference. SDK counts are logical requests and reported input plus output tokens. Results vary with network, hardware and page content.

| Step | Model calls | Tokens | Elapsed |
|---|---:|---:|---:|
| Learn three sites | 9 | 14,595 | 23.16 s |
| Visit all three again | 0 | 0 | 7.87 s |
| Simulate a new badge on Resend | 3 | 4,830 | 11.89 s |
| Replay the changed layout | 0 | 0 | 10.57 s |

The captured run found Postmark Basic at $15, Resend Pro at $20 and Loops Growth at $49 per month. These are observed entry prices. Included volume, contacts and features differ. Use the source links to check current terms.

## Run locally

Tested on macOS Apple Silicon with Python 3.11, Google Chrome and llama.cpp. Install Chrome and a recent llama.cpp build providing llama-server. On macOS with Homebrew, run `brew install llama.cpp python@3.11`. The first model launch downloads about 2.3 GB.

In terminal one, start the local model and wait for it to listen on port 18193.

```sh
llama-server -hf Qwen/Qwen3-4B-GGUF:Q4_K_M --port 18193 -c 8192 -np 1 --alias local --reasoning off --temp 0 --seed 42
```

In terminal two, set up a project-local SDK configuration.

```sh
git clone https://github.com/penguinpecker/ClawMemory.git
cd ClawMemory
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
OPENMINION_HOME="$PWD/.runtime" .venv/bin/openminion config init --provider openai
.venv/bin/python agent.py
.venv/bin/python server.py
```

Open [ClawMemory](http://127.0.0.1:4186/). On subsequent launches only the model and server commands are needed. The OpenAI-compatible adapter points to localhost with a dummy credential. No hosted key or Cortensor Portal account is required.

1. Select all three providers and click **Research prices**. Inspect the highlighted plan labels.
2. Click again. Verify zero model calls, fresh timestamps and active source links.
3. Enable **Simulate Resend layout change**. The test inserts a Featured badge in the local browser DOM. No remote page is modified.
4. Run again with simulation enabled. Export the CSV to inspect timestamps, source URLs and the simulation flag.
5. Open the [CSV lab](http://127.0.0.1:4186/csv) to compare your own monthly and annual quotes.

## Building Blocks Tested

- **Agent execution and structured output.** [research.py](research.py) passes up to three nearby text labels to an OpenMinion 0.1.27 Agent. The typed Locator response must select a label actually present. Each turn gets a fresh session ID. Tools are disabled. Playwright controls navigation separately.
- **Verification and memory.** A deterministic parser handles dollar amounts. A per-provider allowlist checks plan names and the same relative line position on up to two cards. Successful offsets are saved atomically. The app owns the skill store and repair logic. The SDK supplies model execution, structured responses, run IDs and statistics.
- **Diagnostics.** The [raw report](assets/live.json) includes offsets, observed labels, timestamps, run IDs and price amounts in cents. Replay bypasses the agent. Browser work still takes time.

## What We Learned

A single typed agent turn produced three logical model calls on this setup. Exposing separate per-stage token totals in the high-level result would make it easier to identify avoidable overhead. The [CSV notes](CSV.md#what-we-learned) document a smaller model returning an unexpected freshness refusal on a column mapping task, including the prompt context and observed run ID. We moved to Qwen3 4B and validate model output before saving.

## Tests and reproduction

With dependencies installed, run offline regression tests without network or a running model.

```sh
.venv/bin/python -m unittest test_research
.venv/bin/python verify.py
```

For end-to-end tests, start the model and replace the normal server command with the following in a clean working directory. Use fresh store names for repeated tests.

```sh
WEB_STORE=web-test.json CLAW_STORE=memory.test.json .venv/bin/python server.py
```

In another terminal in the repo, install FFmpeg for recording and run both Chrome suites. These regenerate tracked examples and videos, so use a disposable checkout.

```sh
brew install ffmpeg
PLAYWRIGHT_SKIP_BROWSER_GC=1 .venv/bin/playwright install ffmpeg
.venv/bin/python browser_test.py
.venv/bin/python test.py
.venv/bin/python demo.py
```

Browser tests check learning, replay, selective repair, CSV export and expected plan names. Offline tests change a price, reject an unknown label and verify that a failed run leaves prior memory untouched. The CSV suite checks reordered columns after restart, invalid amounts and swapped mappings.

## Scope and privacy

This is a local single-user demo. Keep the server bound to loopback. It supports three English-language pricing pages and a three-column USD CSV workflow. New sites, renamed plans, consent walls and different currencies may require parser or allowlist updates. A validated label cannot guarantee equivalent plan terms. No general-purpose web navigation, purchasing or account access is included.

The app stores the last 12 web reports and 20 CSV reports in local JSON. Reset controls clear the corresponding app store. SDK logs and session state under `.runtime` are separate. Avoid sensitive data. The published example data consists of public pricing snippets and fictional CSV rows. The model, Chrome and reference repositories are external dependencies and are not bundled.
