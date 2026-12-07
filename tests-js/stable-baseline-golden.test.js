"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const html=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
const fixture=JSON.parse(fs.readFileSync(path.join(__dirname,"fixtures","golden-2026-12-04.json"),"utf8"));
function loadFunction(name){
 const start=html.indexOf("function "+name+"(");
 assert.ok(start>=0,name+" must exist in index.html");
 const end=html.indexOf("\n}",start);
 assert.ok(end>start,"function closing brace must exist: "+name);
 return vm.runInNewContext("("+html.slice(start,end+2)+")");
}
const technical=loadFunction("calculateTechnicalPartialScore");
const institutional=loadFunction("calculateInstitutionalPartialScore");
test("golden baseline is pinned to 2026-12-04 and two distinct markets",()=>{
 assert.equal(fixture.baseline_date,"2026-12-04");
 assert.deepEqual(fixture.stocks.map(x=>x.market+":"+x.symbol),["TWSE:2330","TPEX:3105"]);
});
for(const stock of fixture.stocks){
 test("golden "+stock.market+" "+stock.symbol+" provisional scores remain unchanged",()=>{
  const t=technical({...stock.technical,latest:fixture.baseline_date});
  const f=institutional({
   inst5:{total:{status:"complete",observations:stock.institutional.observations5,net_shares:stock.institutional.flow5}},
   inst20:{total:{status:"complete",observations:stock.institutional.observations20,net_shares:stock.institutional.flow20}}
  });
  assert.ok(t,"technical data must be complete");
  assert.ok(f,"institutional 5/20-day data must be complete");
  assert.equal(t.score,stock.expected.technicalScore);
  assert.equal(f.score,stock.expected.institutionalScore);
  assert.equal(t.score+f.score,stock.expected.subtotal);
  assert.equal(t.as_of_date,fixture.baseline_date);
 });
}
test("golden institutional fixture refuses incomplete observation windows",()=>{
 const stock=fixture.stocks.find(x=>x.symbol==="3105");
 const result=institutional({
  inst5:{total:{status:"complete",observations:4,net_shares:stock.institutional.flow5}},
  inst20:{total:{status:"complete",observations:20,net_shares:stock.institutional.flow20}}
 });
 assert.equal(result,null);
});
