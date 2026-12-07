"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {latestSnapshots, buildAggregates, createSupabaseReader} = require("../api/lib/verified-institutional");

test("deduplicates multiple successful captures to the latest capture per market date", () => {
  const rows = [
    {trade_date: "2026-12-04", captured_at: "2026-12-07T05:16:33Z"},
    {trade_date: "2026-12-04", captured_at: "2026-12-07T05:17:48Z"},
    {trade_date: "2026-12-03", captured_at: "2026-12-06T05:00:00Z"}
  ];
  assert.deepEqual(latestSnapshots(rows).map(x => x.captured_at), [
    "2026-12-07T05:17:48Z", "2026-12-06T05:00:00Z"
  ]);
});

test("does not use an older snapshot row when the latest capture lacks that stock", () => {
  const snapshots = [
    {trade_date: "2026-12-04", captured_at: "2026-12-07T05:17:48Z"}
  ];
  const flows = [
    {trade_date: "2026-12-04", captured_at: "2026-12-07T05:16:33Z", foreign_net: 100,
      trust_net: 10, dealer_net: 5, total_net: 115}
  ];
  const result = buildAggregates(snapshots, flows);
  assert.equal(result.aggregates.inst5.foreign.status, "insufficient_coverage");
  assert.equal(result.aggregates.inst5.foreign.net_shares, null);
  assert.deepEqual(result.missing_stock_dates, ["2026-12-04"]);
});

test("complete 5-day aggregation sums all four groups only when every date is present", () => {
  const dates = Array.from({length: 5}, (_, i) => ({
    trade_date: "2026-12-" + String(4 - i).padStart(2, "0"),
    captured_at: "capture-" + i
  }));
  const flows = dates.map((d, i) => ({
    ...d, foreign_net: i + 1, trust_net: 2, dealer_net: 3, total_net: i + 6
  }));
  const result = buildAggregates(dates, flows);
  assert.equal(result.aggregates.inst5.foreign.net_shares, 15);
  assert.equal(result.aggregates.inst5.trust.net_shares, 10);
  assert.equal(result.aggregates.inst5.dealer.net_shares, 15);
  assert.equal(result.aggregates.inst5.total.net_shares, 40);
  assert.equal(result.aggregates.inst20.total.status, "insufficient_coverage");
});

test("failed or unmarked snapshots are absent from the reader and cannot be aggregated", () => {
  const result = buildAggregates([], [
    {trade_date: "2026-12-04", captured_at: "failed", foreign_net: 100,
      trust_net: 0, dealer_net: 0, total_net: 100}
  ]);
  assert.equal(result.trading_days_found, 0);
  assert.equal(result.aggregates.inst5.total.net_shares, null);
});

test("reader queries only the limited verified views and uses latest snapshot timestamps", async () => {
  const calls = [];
  const fetchImpl = async (url, options) => {
    calls.push({url, options});
    const parsed = new URL(url);
    if (parsed.pathname.endsWith("v_verified_institutional_snapshot_dates")) {
      return {ok: true, json: async () => [{market: "TWSE", trade_date: "2026-12-04",
        captured_at: "2026-12-07T05:17:48Z", rows_inserted: 1, matched_rows: 1, unique_symbols: 1}]};
    }
    return {ok: true, json: async () => [{market: "TWSE", symbol: "2330", trade_date: "2026-12-04",
      captured_at: "2026-12-07T05:17:48Z", foreign_net: 20, trust_net: 5, dealer_net: 1, total_net: 26}]};
  };
  const reader = createSupabaseReader({url: "https://example.supabase.co", key: "public-test-key", fetchImpl});
  const result = await reader.history({market: "TWSE", symbol: "2330", to: "2026-12-04"});
  assert.equal(result.latest_daily.foreign_net, 20);
  assert.equal(calls.length, 2);
  assert.ok(calls.every(x => x.url.includes("v_verified_institutional_")));
  assert.ok(calls.every(x => x.options.headers.apikey === "public-test-key"));
});


test("daily reader paginates beyond PostgREST's default 1000-row cap", async () => {
  const calls = [];
  const makeRow = i => ({market:"TWSE",symbol:String(1000+i).slice(-4),trade_date:"2026-12-04",
    foreign_net:1,trust_net:2,dealer_net:3,total_net:6,captured_at:"2026-12-07T05:17:48Z",
    source_endpoint:"TWSE T86"});
  const fetchImpl = async (url, options) => {
    calls.push({url, options});
    const range = options.headers.Range;
    const start = Number(range.split("-")[0]);
    const rows = start === 0 ? Array.from({length:1000},(_,i)=>makeRow(i))
      : Array.from({length:68},(_,i)=>makeRow(1000+i));
    return {ok:true,json:async()=>rows};
  };
  const reader = createSupabaseReader({url:"https://example.supabase.co",key:"public-test-key",fetchImpl});
  const rows = await reader.daily({market:"TWSE",date:"2026-12-04"});
  assert.equal(rows.length,1068);
  assert.deepEqual(calls.map(x=>x.options.headers.Range),["0-999","1000-1999"]);
});
