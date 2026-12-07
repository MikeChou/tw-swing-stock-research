"use strict";
const {createSupabaseReader} = require("./lib/verified-institutional");

module.exports = async function handler(req, res) {
  res.setHeader("Cache-Control", "s-maxage=300, stale-while-revalidate=60");
  res.setHeader("Access-Control-Allow-Origin", "*");
  if (req.method === "OPTIONS") { res.status(204).end(); return; }
  const market = String(req.query?.market || "").toUpperCase();
  const symbol = String(req.query?.symbol || "").trim();
  const to = String(req.query?.to || "");
  if (!["TWSE", "TPEX"].includes(market) || !/^\d{4}$/.test(symbol) || !/^\d{4}-\d{2}-\d{2}$/.test(to)) {
    res.status(400).json({status: "error", error: "請提供 market、四碼 symbol、to=YYYY-MM-DD"});
    return;
  }
  const parsedDate = new Date(to + "T00:00:00Z");
  if (!Number.isFinite(parsedDate.getTime()) || parsedDate.toISOString().slice(0, 10) !== to) {
    res.status(400).json({status: "error", error: "日期無效"});
    return;
  }
  try {
    const reader = createSupabaseReader({
      url: process.env.SUPABASE_URL,
      key: process.env.SUPABASE_PUBLISHABLE_KEY
    });
    const result = await reader.history({market, symbol, to});
    res.status(200).json({
      ...result, market, symbol, to,
      data_source: "Supabase verified institutional snapshots",
      aggregation_basis: "latest complete succeeded snapshot per market trading date"
    });
  } catch (error) {
    res.status(502).json({status: "error", market, symbol, to, error: String(error.message || error)});
  }
};
