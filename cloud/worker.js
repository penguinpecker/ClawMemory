import puppeteer from "@cloudflare/puppeteer";
const providers = {
  Resend: ["resend.com", ["Pro", "Scale"]],
  Postmark: ["postmarkapp.com", ["Basic", "Pro", "Platform"]],
  Loops: ["loops.so", ["Growth"]],
};
async function infer(env, prompt) {
  const result = await env.AI.run("@cf/meta/llama-3.1-8b-instruct-fast", {
    messages: [{ role: "user", content: prompt }],
    temperature: 0,
    max_tokens: 100,
  });
  return {
    answer: result.response.trim(),
    tokens: result.usage?.total_tokens ?? null,
    calls: 1,
  };
}
async function inspect(browser, name, drift, skills, env) {
  const [host, known] = providers[name],
    source = "https://" + host + "/pricing";
  const page = await browser.newPage();
  let text;
  try {
    await page.goto(source, { waitUntil: "domcontentloaded", timeout: 22000 });
    await page.waitForFunction(
      () => /\$[1-9][0-9,.]*\s*\/\s*mo/.test(document.body.innerText),
      { timeout: 10000 },
    );
    text = await page.evaluate(() => document.body.innerText);
  } finally {
    await page.close();
  }
  let lines = text
    .split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
  if (drift && name === "Resend")
    lines = lines.flatMap((x) => (x === "Recommended" ? [x, "Featured"] : [x]));
  const flat = lines.join("\n");
  const cards = Array.from(
    flat.matchAll(/^\$([\d,]+(?:\.\d{1,2})?)\s*\/\s*mo(?:nth)?\s*$/gm),
    (m) => ({
      labels: flat.slice(0, m.index).trim().split("\n").slice(-3),
      cents: Math.round(Number(m[1].replaceAll(",", "")) * 100),
    }),
  ).filter((x) => x.cents > 0);
  if (!cards.length) throw Error(name + " has no matching monthly price.");
  const { labels, cents } = cards[0];
  const valid = (k) =>
    [1, 2, 3].includes(k) &&
    cards
      .slice(0, name === "Loops" ? 1 : 2)
      .every((c) => known.includes(c.labels.at(-k)));
  let offsets = skills[name] || [],
    offset = offsets.find(valid),
    mode = "Replay",
    calls = 0,
    tokens = 0;
  if (!offset) {
    mode = offsets.length ? "Repair" : "Learn";
    const out = await infer(
      env,
      "Select the subscription tier name from these nearby labels. Ignore Recommended, Featured and calls to action. Output the exact tier name only, without quotes. " +
        JSON.stringify(labels),
    );
    offset =
      labels.length -
      labels.findIndex(
        (x) =>
          x.toLowerCase() === out.answer.replace(/[".]/g, "").toLowerCase(),
      );
    if (!valid(offset))
      throw Error(name + " could not verify the tier. Try again.");
    calls = out.calls;
    tokens = out.tokens;
  }
  return {
    name,
    source,
    plan: labels.at(-offset),
    offset,
    labels,
    cents,
    mode,
    calls,
    tokens,
  };
}
export default {
  async fetch(req, env) {
    const path = new URL(req.url).pathname;
    if (
      req.method !== "POST" ||
      req.headers.get("origin") !== new URL(req.url).origin ||
      req.headers.get("content-type") !== "application/json" ||
      Number(req.headers.get("content-length") || 9999) > 2000
    )
      return new Response("Invalid request", { status: 403 });
    if (
      !(
        await env.LIMIT.limit({
          key: req.headers.get("cf-connecting-ip") || "unknown",
        })
      ).success
    )
      return Response.json(
        { error: "Please wait one minute and try again." },
        { status: 429 },
      );
    try {
      const { names, skills, drift } = await req.json();
      if (
        path !== "/web" ||
        !Array.isArray(names) ||
        !names.length ||
        names.length > 3 ||
        new Set(names).size !== names.length ||
        !names.every(
          (n) => typeof n === "string" && Object.hasOwn(providers, n),
        )
      )
        return Response.json(
          { error: "Select a supported provider." },
          { status: 400 },
        );
      const start = Date.now();
      const browser = await puppeteer.launch(env.BROWSER);
      try {
        const results = await Promise.allSettled(
          names.map((n) => inspect(browser, n, drift, skills, env)),
        );
        const failed = results.findIndex((x) => x.status === "rejected");
        if (failed >= 0) {
          console.error(String(results[failed].reason));
          return Response.json(
            {
              error:
                names[failed] +
                " failed verification. " +
                String(results[failed].reason).slice(0, 100),
            },
            { status: 502 },
          );
        }
        return Response.json({
          at: new Date().toISOString(),
          rows: results.map((x) => x.value).sort((a, b) => a.cents - b.cents),
          seconds: (Date.now() - start) / 1000,
          simulated: !!drift,
        });
      } finally {
        await browser.close();
      }
    } catch (err) {
      console.error(String(err));
      return Response.json(
        { error: "Cloud service unavailable. Please retry." },
        { status: 502 },
      );
    }
  },
};
