// Spinode Public Data API quickstart (RapidAPI), Node.js 18+.
//
// Usage:
//   export RAPIDAPI_KEY="YOUR_RAPIDAPI_KEY"
//   node examples/quickstart.mjs

const HOST = "spinode-public-data.p.rapidapi.com";

const CALLS = [
  ["/v1/domain-dns-ssl", { domain: "spinode.cc" }],
  ["/v1/macro-fx", { baseCurrency: "USD", quoteCurrencies: "EUR,GBP" }],
];

const apiKey = process.env.RAPIDAPI_KEY;
if (!apiKey) {
  console.error(
    "Set RAPIDAPI_KEY first. Get a free key at https://rapidapi.com/spinodehong/api/spinode-public-data",
  );
  process.exit(1);
}

const headers = { "x-rapidapi-key": apiKey, "x-rapidapi-host": HOST };
let failed = false;

for (const [path, params] of CALLS) {
  const url = new URL(`https://${HOST}${path}`);
  for (const [k, v] of Object.entries(params)) url.searchParams.set(k, v);
  const res = await fetch(url, { headers });
  console.log(`\n=== GET ${path} ${JSON.stringify(params)} -> HTTP ${res.status} ===`);
  const text = await res.text();
  try {
    console.log(JSON.stringify(JSON.parse(text), null, 2).slice(0, 4000));
  } catch {
    console.log(text.slice(0, 2000));
  }
  if (!res.ok) failed = true;
}

process.exit(failed ? 1 : 0);
