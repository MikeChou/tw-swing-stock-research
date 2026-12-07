const TWSE_URL = "https://www.twse.com.tw/rwd/zh/fund/T86";
const TPEX_URL = "https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade";
const n = v => {
  if (v === null || v === undefined) return null;
  const s = String(v).trim().replace(/,/g, "").replace(/[()]/g, "");
  if (!s || s === "-" || s === "--") return null;
  const x = Number(s);
  return Number.isFinite(x) ? x : null;
};
const roc = iso => {
  const [y,m,d] = iso.split("-");
  return (Number(y)-1911)+"/"+m+"/"+d;
};
const isoDate = value => {
  const s=String(value||"").trim();
  let m=s.match(/^(\d{3,4})[\/-](\d{1,2})[\/-](\d{1,2})$/);
  if(m){let y=Number(m[1]);if(y<1911)y+=1911;return y+"-"+m[2].padStart(2,"0")+"-"+m[3].padStart(2,"0");}
  m=s.match(/^(\d{4})(\d{2})(\d{2})$/);
  return m?m[1]+"-"+m[2]+"-"+m[3]:s;
};
const clean = s => String(s||"").replace(/\s/g,"").replace(/[()（）]/g,"");
function pickIndex(fields, tests) {
  const fs=fields.map(clean);
  for(const test of tests){const i=fs.findIndex(f=>test(f));if(i>=0)return i;}
  return -1;
}
function normalizeRows(payload, market, date) {
  let fields=[], rows=[];
  if(Array.isArray(payload.data)&&Array.isArray(payload.fields)){fields=payload.fields;rows=payload.data;}
  if(Array.isArray(payload.tables)){
    const table=payload.tables.find(t=>Array.isArray(t.fields)&&Array.isArray(t.data)&&t.data.length);
    if(table){fields=table.fields;rows=table.data;}
  }
  if(!fields.length||!rows.length)throw new Error(market+" 法人資料格式錯誤或無資料");
  const codeI=pickIndex(fields,[f=>f==="證券代號"||f==="代號"]);
  const nameI=pickIndex(fields,[f=>f==="證券名稱"||f==="名稱"]);
  const foreignI=pickIndex(fields,[f=>f.includes("外陸資買賣超股數")&&!f.includes("外資自營商")&&!f.includes("外資及陸資買賣超股數") ,f=>f.includes("外資及陸資買賣超股數")&&!f.includes("外資自營商")]);
  const trustI=pickIndex(fields,[f=>f.includes("投信買賣超股數")]);
  const dealerI=pickIndex(fields,[f=>f.includes("自營商買賣超股數")&&!f.includes("自行買賣")&&!f.includes("避險")]);
  const totalI=pickIndex(fields,[f=>f.includes("三大法人買賣超股數")]);
  if([codeI,foreignI,trustI,dealerI].some(i=>i<0))throw new Error(market+" 缺少必要法人欄位："+fields.join("|"));
  return rows.map(row=>{
    const get=i=>i<0?null:n(row[i]);
    const symbol=String(row[codeI]||"").trim();
    if(!/^\d{4,6}$/.test(symbol))return null;
    const foreign=get(foreignI),trust=get(trustI),dealer=get(dealerI);
    if([foreign,trust,dealer].some(v=>v===null))return null;
    return {market,symbol,name:nameI>=0?String(row[nameI]||"").trim():"",trade_date:date,
      foreign_net_shares:foreign,trust_net_shares:trust,dealer_net_shares:dealer,
      total_net_shares:totalI>=0?get(totalI):foreign+trust+dealer,
      source:market==="TWSE"?"TWSE T86 三大法人買賣超日報":"TPEx 上櫃股票三大法人買賣明細"};
  }).filter(Boolean);
}
async function fetchJson(url, market){
  const r=await fetch(url,{headers:{accept:"application/json","user-agent":"Mozilla/5.0 tw-swing-stock-research"},cache:"no-store"});
  if(!r.ok)throw new Error(market+" HTTP "+r.status);
  const p=await r.json();
  if(p.stat&&/查詢日期.*錯誤|沒有符合條件/i.test(p.stat))throw new Error(market+" "+p.stat);
  return p;
}
module.exports=async function handler(req,res){
  res.setHeader("Cache-Control","s-maxage=900, stale-while-revalidate=300");
  res.setHeader("Access-Control-Allow-Origin","*");
  if(req.method==="OPTIONS"){res.status(204).end();return;}
  const date=String(req.query?.date||"").replace(/-/g,"");
  if(!/^\d{8}$/.test(date)){res.status(400).json({status:"error",error:"請提供 date=YYYYMMDD"});return;}
  const iso=date.slice(0,4)+"-"+date.slice(4,6)+"-"+date.slice(6,8);
  const tpexDate=roc(iso);
  const settled=await Promise.allSettled([
    fetchJson(TWSE_URL+"?date="+date+"&selectType=ALL&response=json","TWSE"),
    fetchJson(TPEX_URL+"?type=Daily&sect=EW&date="+encodeURIComponent(tpexDate)+"&id=&response=json","TPEx")
  ]);
  const markets={},errors={};
  for(let i=0;i<settled.length;i++){
    const market=i===0?"TWSE":"TPEX";
    if(settled[i].status!=="fulfilled"){errors[market]=String(settled[i].reason?.message||settled[i].reason);continue;}
    try{markets[market]=normalizeRows(settled[i].value,market,iso);}
    catch(e){errors[market]=String(e.message||e);}
  }
  const rows=Object.values(markets).flat();
  const status=Object.keys(markets).length===2?"ok":Object.keys(markets).length===1?"partial":"error";
  res.status(rows.length?200:502).json({status,trade_date:iso,markets:Object.fromEntries(Object.entries(markets).map(([k,v])=>[k,{count:v.length}])),errors,total_count:rows.length,rows});
};
