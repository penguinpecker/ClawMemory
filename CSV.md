# ClawMemory
[Open the CSV lab](https://clawmemory.penguinpecker1.workers.dev/csv) to learn a price-sheet layout, compare new vendors, and adapt when the export changes. Try the fictional sample data or paste your own quotes.


## Building Blocks Tested
The hosted version matches explicit monthly and annual column names in the browser. In the Python version, OpenMinion 0.1.27 Agent.run receives headers only, tools disabled, isolated session per inference, typed Pydantic output, execution ID and usage stats. ClawMemory owns the mapping store, field checks, integer-cent math and export. A new header set triggers another inference. Reordered columns reuse the mapping. Validation checks exact coverage, period labels and numeric inputs. It cannot verify the truth of supplied prices or detect swapped values under unchanged labels. A new layout after the first is called Repair even if it is a different supplier. This is a scoped workflow, not arbitrary browser automation.


## What We Learned
On macOS with Qwen2.5 Coder 1.5B Q4_K_M and SDK 0.1.27, an untyped Agent with tools disabled asked to match Vendor, Annual USD and Monthly USD to company, monthly and annual sometimes returned a freshness refusal about exact-date finance evidence. Expected a mapping. One observed run was 5c78e02329064812852d4ae210648872. This is model-dependent and the root cause is unconfirmed. A documented extraction-only mode and a distinct diagnostic for freshness refusals would make this easier to investigate. Switching to Qwen3 4B with typed output passed the included scenarios. The SDK call stats also showed three logical model requests per successful new layout, making reuse valuable.
