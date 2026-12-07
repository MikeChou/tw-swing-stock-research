"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const {filterThroughDate}=require("../api/history.js");
test("history API excludes trading sessions after requested end date",()=>{
 const rows=[
  {trade_date:"2026-12-03"},
  {trade_date:"2026-12-04"},
  {trade_date:"2026-12-07"}
 ];
 assert.deepEqual(filterThroughDate(rows,"2026-12-04"),rows.slice(0,2));
});
test("history API keeps all rows when end date is latest session",()=>{
 const rows=[{trade_date:"2026-12-03"},{trade_date:"2026-12-04"}];
 assert.deepEqual(filterThroughDate(rows,"2026-12-04"),rows);
});
