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
 const brace=html.indexOf("{",start);let depth=0,quote=null,escape=false;
 for(let i=brace;i<html.length;i++){
  const c=html[i];
  if(quote){if(escape)escape=false;else if(c==="\\")escape=true;else if(c===quote)quote=null;continue;}
  if(c==='"'||c==="'"||c==="\x60"){quote=c;continue;}
  if(c==="{")depth++;
  if(c==="}"&&--depth===0)return vm.runInNewContext("("+html.slice(start,i+1)+")");
 }
 throw new Error("unterminated function "+name);
}
const technical=loadFunction("calculateTechnicalPartialScore");
const institutional=loadFunction("calculateInstitutionalPartialScore");
test("technical component follows existing 20-point provisional formula",()=>{
 const result=technical({latestClose:110,sma20:105,sma60:100,macd:2,signal:1,rsi14:60,vr20:150,latest:"2026-12-04"});
 assert.equal(result.score,20);assert.equal(result.max,20);assert.equal(result.reasons.length,5);
});
test("technical component returns null rather than treating missing indicators as zero",()=>{
 assert.equal(technical({latestClose:110,sma20:105,sma60:100,macd:2,signal:1,rsi14:null,vr20:150}),null);
});
test("technical component respects existing threshold boundaries",()=>{
 const result=technical({latestClose:100,sma20:105,sma60:100,macd:1,signal:2,rsi14:71,vr20:310});
 assert.equal(result.score,5);
});
test("VR20 percentage scale correctly maps 1.2–3.0x volume to 120–300 percent",()=>{
 const base={latestClose:100,sma20:90,sma60:80,macd:2,signal:1,rsi14:60};
 assert.equal(technical({...base,vr20:120}).score,20);
 assert.equal(technical({...base,vr20:300}).score,20);
 assert.equal(technical({...base,vr20:119.9}).score,18);
 assert.equal(technical({...base,vr20:300.1}).score,18);
});
function agg(flow5,flow20,obs5=5,obs20=20,status5="complete",status20="complete"){
 return {inst5:{total:{status:status5,observations:obs5,net_shares:flow5}},inst20:{total:{status:status20,observations:obs20,net_shares:flow20}}};
}
test("institutional component uses complete 5-day and 20-day totals",()=>{
 assert.equal(institutional(agg(100,-50)).score,8);
 assert.equal(institutional(agg(-100,-50)).score,2);
 assert.equal(institutional(agg(100,50)).score,18);
});
test("institutional component refuses incomplete periods and missing values",()=>{
 assert.equal(institutional(agg(100,50,4,20)),null);
 assert.equal(institutional(agg(100,50,5,19)),null);
 assert.equal(institutional(agg(100,50,5,20,"partial","complete")),null);
 assert.equal(institutional(agg(null,50)),null);
});

const calcTechnical=loadFunction("calcTechnical");
test("uncertified corporate-action coverage uses raw closes, not partial adjusted values",()=>{
 const rows=Array.from({length:60},(_,i)=>({trade_date:"2026-01-"+String(i+1).padStart(2,"0"),close:100+i,adjusted_close:200+i,volume_shares:1000}));
 assert.equal(calcTechnical(rows,"not_certified").latestClose,159);
});
test("certified corporate-action coverage may use the complete adjusted-close series",()=>{
 const rows=Array.from({length:60},(_,i)=>({trade_date:"2026-01-"+String(i+1).padStart(2,"0"),close:100+i,adjusted_close:200+i,volume_shares:1000}));
 assert.equal(calcTechnical(rows,"certified").latestClose,259);
});
