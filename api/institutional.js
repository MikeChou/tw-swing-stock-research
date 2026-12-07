"use strict";
const {createSupabaseReader} = require("./lib/verified-institutional");

module.exports = async function handler(req, res) {
  res.setHeader("Cache-Control", "s-maxage=300, stale-while-revalidate=60");
  res.setHeader("Access-Control-Allow-Origin", "*");
  if (req.method === "OPTIONS") { res.status(204).end(); return; }
  const date = String(req.query?.date || "").replace(/-/g, "");
  if (!/^\d{8}$/.test(date)) {
    res.status(400).json({status: "error", error: "請提供 date=YYYYMMDD"});
    return;
  }
  const iso = date.slice(0, 4) + "-" + date.slice(4, 6) + "-" + date.slice(6, 8);
  try {
    const reader = createSupabaseReader({
      url: process.env.SUPABASE_URL,
      key: process.env.SUPABASE_PUBLISHABLE_KEY
    });
    const markets = {};
    const errors = {};
    const results = await Promise.allSettled([
      reader.daily({market: "TWSE", date: iso}),
      reader.daily({market: "TPEX", date: iso})
    ]);
    for (let i = 0; i < results.length; i++) {
      const key = i === 0 ? "TWSE" : "TPEX";
      if (results[i].status === "fulfilled") markets[key] = results[i].value;
      else errors[key] = String(results[i].reason?.message || results[i].reason);
    }
    const rows = Object.values(markets).flat();
    const count = Object.keys(markets).length;
    res.status(count === 2 ? 200 : count === 1 ? 206 : 502).json({
      status: count === 2 ? "ok" : count === 1 ? "partial" : "error",
      trade_date: iso,
      markets: Object.fromEntries(Object.entries(markets).map(([key, value]) => [key, {count: value.length}])),
      errors,
      total_count: rows.length,
      rows,
      source: "Supabase v_verified_institutional_flows; only succeeded and fully matched snapshots"
    });
  } catch (error) {
    res.status(502).json({status: "error", error: String(error.message || error)});
  }
};
