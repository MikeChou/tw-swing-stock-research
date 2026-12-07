"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const html=fs.readFileSync(path.join(__dirname,"..","index.html"),"utf8");
const start=html.indexOf("function historyReady(");
assert.ok(start>=0,"historyReady must gate technical indicator calculations");
const bodyStart=html.indexOf("{",start)+1;
const bodyEnd=html.indexOf("\n}",bodyStart);
const ready=vm.runInNewContext("(function(p,httpOk,requestedTo){"+html.slice(bodyStart,bodyEnd)+"})");
function payload(overrides={}) {
 const rows=Array.from({length:65},(_,i)=>({trade_date:new Date(Date.UTC(2026,8,1+i)).toISOString().slice(0,10)}));
 return {status:"ok",count:65,to:rows.at(-1).trade_date,errors:[],rows,...overrides};
}
test("complete ordered 60+ session history is accepted",()=>assert.equal(ready(payload(),true),true));
test("partial API responses are rejected even when they contain 60 rows",()=>assert.equal(ready(payload({status:"partial"}),true),false));
test("source errors, count mismatch and duplicate dates are rejected",()=>{
 assert.equal(ready(payload({errors:[{error:"one month failed"}]}),true),false);
 assert.equal(ready(payload({count:64}),true),false);
 const p=payload();p.rows[4].trade_date=p.rows[3].trade_date;
 assert.equal(ready(p,true),false);
});
test("history after selected snapshot date is rejected",()=>assert.equal(ready(payload(),true,"2026-12-04"),false));
test("HTTP failures and insufficient history are rejected",()=>{
 assert.equal(ready(payload(),false),false);
 assert.equal(ready(payload({rows:[],count:0,to:null}),true),false);
});
