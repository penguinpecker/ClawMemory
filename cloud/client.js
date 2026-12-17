function loadStore(key) {
  return JSON.parse(localStorage.getItem(key) || '{"skills":{},"runs":[]}');
}
async function request(path, body) {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const result = await r.json();
  if (!r.ok || result.error) throw Error(result.error || "Request failed");
  return result;
}
async function webRun(clear, names, drift) {
  if (clear) {
    localStorage.removeItem("web");
    return loadStore("web");
  }
  const db = loadStore("web");
  const r = await request("/web", { names, skills: db.skills, drift });
  for (const row of r.rows)
    db.skills[row.name] = [
      ...new Set([...(db.skills[row.name] || []), row.offset]),
    ];
  db.runs = [r, ...db.runs].slice(0, 12);
  localStorage.setItem("web", JSON.stringify(db));
  return db;
}
async function csvRun(path, text) {
  if (path === "/reset") {
    localStorage.removeItem("csv");
    return loadStore("csv");
  }
  const start = performance.now(),
    db = loadStore("csv");
  const parsed = Papa.parse(text.trim(), { delimiter: "," });
  const [h, ...rows] = parsed.data.map((row) => row.map((s) => s.trim()));
  if (
    parsed.errors.length ||
    h.length !== 3 ||
    new Set(h).size !== 3 ||
    !h.every((x) => /^[a-zA-Z][a-zA-Z _-]{0,31}$/.test(x)) ||
    !rows.length ||
    rows.length > 100 ||
    rows.some((r) => r.length !== 3)
  )
    throw Error("Use 3 distinct headers and 1–100 rows.");
  const key = [...h].sort().join("|");
  let mapping = db.skills[key],
    mode = mapping ? "Replay" : db.runs.length ? "Repair" : "Learn",
    calls = 0,
    tokens = 0;
  if (!mapping) {
    const monthly = h.filter(x=>/month|mo$/i.test(x))
    const annual = h.filter(x=>/year|annual|yr$/i.test(x))
    if(monthly.length !== 1 || annual.length !== 1 || monthly[0]===annual[0])
      throw Error("Use distinct monthly and annual column labels.")
    mapping={monthly:monthly[0],annual:annual[0],company:h.find(x=>x!==monthly[0]&&x!==annual[0])}
  }
  if (
    [mapping.company, mapping.monthly, mapping.annual].sort().join("|") !==
      key ||
    !/month|mo$/i.test(mapping.monthly) ||
    !/year|annual|yr$/i.test(mapping.annual)
  )
    throw Error("Could not verify monthly and yearly columns.");
  const names = new Set();
  function money(s) {
    if (!/^\$?\d{1,8}(?:\.\d{1,2})?$/.test(s))
      throw Error("Use nonnegative prices with up to two decimals.");
    return Math.round(Number(s.replace("$", "")) * 100);
  }
  const report = rows
    .map((row) => {
      const name = row[h.indexOf(mapping.company)];
      if (!name || /^[=+@-]/.test(name) || names.has(name))
        throw Error("Use a distinct vendor name for each row.");
      names.add(name);
      const month = money(row[h.indexOf(mapping.monthly)]),
        year = money(row[h.indexOf(mapping.annual)]);
      return { name, month, year, savings: 12 * month - year };
    })
    .sort((a, b) => a.year - b.year);
  db.skills[key] = mapping;
  db.runs = [
    {
      mapping,
      report,
      mode,
      calls,
      tokens,
      ms: Math.round((performance.now() - start) * 100) / 100,
    },
    ...db.runs,
  ].slice(0, 20);
  localStorage.setItem("csv", JSON.stringify(db));
  return db;
}
