"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const html=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
function loadFunction(name){
 const start=html.indexOf("function "+name+"(");
 assert.ok(start>=0,name+" must exist in index.html");
 const end=html.indexOf("\\n}",start);
 assert.ok(end>start,"function closing brace must exist: "+name);
 return vm.runInNewContext("("+html.slice(start,end+2)+")");
}
const select=loadFunction("selectInstitutionalDailyRow");
test("exact-date institutional daily row takes precedence over fallback",()=>{
 const exact={market:"TPEX",symbol:"3105",trade_date:"2026-12-04",total_net_shares:123};
 const latest={market:"TPEX",symbol:"3105",trade_date:"2026-12-03",total_net_shares:456};
 const result=select([exact],latest,"TPEX","3105","2026-12-04");
 assert.equal(result.row,exact);
 assert.equal(result.isStale,false);
});
test("missing exact-date row falls back to latest verified row and flags date mismatch",()=>{
 const latest={market:"TPEX",symbol:"3105",trade_date:"2026-12-03",total_net_shares:456};
 const result=select([],latest,"TPEX","3105","2026-12-04");
 assert.equal(result.row,latest);
 assert.equal(result.isStale,true);
});
test("no exact or fallback row remains unavailable rather than zero",()=>{
 const result=select([],null,"TPEX","3105","2026-12-04");
 assert.equal(result.row,null);
 assert.equal(result.isStale,false);
});
