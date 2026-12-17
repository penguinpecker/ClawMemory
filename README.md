<p align="center"><img src="assets/logo.svg" width="88" alt="ClawMemory logo"></p>
<h1 align="center">ClawMemory</h1>
<p align="center"><strong>Remember how to find a price. Read the price again every time.</strong></p>
<p align="center"><a href="https://clawmemory.penguinpecker1.workers.dev">Open ClawMemory</a> · <a href="assets/live.json">Inspect the run evidence</a> · <a href="CSV.md">Try the CSV lab</a></p>

A team choosing a transactional email provider can check [Resend](https://resend.com/pricing), [Postmark](https://postmarkapp.com/pricing) and [Loops](https://loops.so/pricing) in one run. ClawMemory opens each site in Chrome, finds the first paid monthly card and records which label belongs to its price. The next check reads fresh prices without sending the same task back to the model. If verification fails, only the affected site needs another inference.

The [hosted app](https://clawmemory.penguinpecker1.workers.dev) uses Cloudflare Browser Run and Workers AI. The Python implementation uses the [OpenMinion Python SDK](https://github.com/openminion/openminion) to identify plan labels with a local model. Chrome reads current prices on every visit.

![Three verified plan labels, source links and a zero-call replay](assets/replay.png)

## Recorded experiment with OpenMinion

One Chrome session on December 17, 2026. Times include browser startup, navigation, verification and any inference. SDK counts are logical requests and reported input plus output tokens. Results vary with network, hardware and page content.

| Step | Model calls | Tokens | Elapsed |
|---|---:|---:|---:|
| Learn three sites | 9 | 14,595 | 23.16 s |
| Visit all three again | 0 | 0 | 7.87 s |
| Simulate a new badge on Resend | 3 | 4,830 | 11.89 s |
| Replay the changed layout | 0 | 0 | 10.57 s |

The captured run found Postmark Basic at $15, Resend Pro at $20 and Loops Growth at $49 per month. These are observed entry prices. Included volume, contacts and features differ. Use the source links to check current terms.


## Building Blocks Tested

- **Agent execution and structured output.** [research.py](research.py) passes up to three nearby text labels to an OpenMinion 0.1.27 Agent. The typed Locator response must select a label actually present. Each turn gets a fresh session ID. Tools are disabled. Playwright controls navigation separately.
- **Verification and memory.** A deterministic parser handles dollar amounts. A per-provider allowlist checks plan names and the same relative line position on up to two cards. Successful offsets are saved atomically. The app owns the skill store and repair logic. The SDK supplies model execution, structured responses, run IDs and statistics.
- **Diagnostics.** The [raw report](assets/live.json) includes offsets, observed labels, timestamps, run IDs and price amounts in cents. Replay bypasses the agent. Browser work still takes time.

## What We Learned

A single typed agent turn produced three logical model calls on this setup. Exposing separate per-stage token totals in the high-level result would make it easier to identify avoidable overhead. The [CSV notes](CSV.md#what-we-learned) document a smaller model returning an unexpected freshness refusal on a column mapping task, including the prompt context and observed run ID. We moved to Qwen3 4B and validate model output before saving.


## Scope and privacy

ClawMemory supports three English-language pricing pages and a three-column USD CSV workflow. New sites, renamed plans, consent walls and different currencies may require parser or allowlist updates. A validated label cannot guarantee equivalent plan terms. No general-purpose web navigation, purchasing or account access is included.

The hosted app keeps up to 12 web reports and 20 CSV reports in browser storage. CSV parsing and column matching happen entirely in the browser. Clearing memory deletes the corresponding browser history for the app. The Python version stores reports in JSON files and separate SDK logs under `.runtime`.
