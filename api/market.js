const SOURCES = {
  TWSE: "https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL",
  TPEX: "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes"
};
const MASTER_SOURCES = {
  TWSE: "https://openapi.twse.com.tw/v1/opendata/t187ap03_L",
  TPEX: "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"
};
const pick=(row,keys)=>{for(const k of keys){if(row[k]!==undefined&&row[k]!==null&&row[k]!=="")return row[k]}return null};
const num=v=>{if(v===null||v===undefined)return null;const s=String(v).trim().replace(/,/g,"").replace(/%/g,"");if(!s||["-","--","N/A"].includes(s))return null;const n=Number(s);return Number.isFinite(n)?n:null};
const rocDate=v=>{const s=String(v||"").trim();if(/^\d{7}$/.test(s))return (Number(s.slice(0,3))+1911)+"-"+s.slice(3,5)+"-"+s.slice(5,7);return s};
function normalize(row,market){
 const code=pick(row,market==="TWSE"?["Code","證券代號"]:["SecuritiesCompanyCode","Code","證券代號"]);
 const name=pick(row,market==="TWSE"?["Name","證券名稱"]:["CompanyName","Name","證券名稱"]);
 const date=rocDate(pick(row,["Date","資料日期"]));
 const open=num(pick(row,market==="TWSE"?["OpeningPrice","開盤價"]:["Open","OpeningPrice","開盤"]));
 const high=num(pick(row,market==="TWSE"?["HighestPrice","最高價"]:["High","HighestPrice","最高"]));
 const low=num(pick(row,market==="TWSE"?["LowestPrice","最低價"]:["Low","LowestPrice","最低"]));
 const close=num(pick(row,market==="TWSE"?["ClosingPrice","收盤價"]:["Close","ClosingPrice","收盤"]));
 const volume=num(pick(row,market==="TWSE"?["TradeVolume","成交股數"]:["TradingShares","TradeVolume","成交股數"]));
 const turnover=num(pick(row,market==="TWSE"?["TradeValue","成交金額"]:["TransactionAmount","TradeValue","成交金額"]));
 const change=num(pick(row,market==="TWSE"?["Change","漲跌價差"]:["Change","漲跌"]));
 if(!code||!date)return null;
 const prev=close!==null&&change!==null?close-change:null;
 return {market,symbol:String(code).trim(),name:String(name||"").trim(),trade_date:date,open,high,low,close,volume,turnover,change,daily_change_pct:prev>0?Math.round(change/prev*100000)/1000:null,source:market==="TWSE"?"TWSE 官方 OpenAPI":"TPEx 官方 OpenAPI"};
}
async function getSecuritySet(market){
 const response=await fetch(MASTER_SOURCES[market],{headers:{accept:"application/json"},cache:"no-store"});
 if(!response.ok)throw new Error(market+" 主檔 HTTP "+response.status);
 const raw=await response.json();
 if(!Array.isArray(raw)||!raw.length)throw new Error(market+" 官方股票主檔格式錯誤或為空");
 const codes=raw.map(row=>pick(row,market==="TWSE"?["公司代號","Code"]:["SecuritiesCompanyCode","公司代號","Code"]))
  .filter(Boolean).map(x=>String(x).trim()).filter(code=>/^[1-9]\d{3}$/.test(code)&&!(Number(code)>=9101&&Number(code)<=9299));
 if(!codes.length)throw new Error(market+" 官方股票主檔缺少代號欄位");
 return new Set(codes);
}
async function getMarket(market){
 const [response,stockCodes]=await Promise.all([
  fetch(SOURCES[market],{headers:{accept:"application/json"},cache:"no-store"}),
  getSecuritySet(market)
 ]);
 if(!response.ok)throw new Error(market+" HTTP "+response.status);
 const raw=await response.json();
 if(!Array.isArray(raw)||!raw.length)throw new Error(market+" 回傳格式不是有效資料陣列");
 const rows=raw.filter(x=>x&&typeof x==="object").map(x=>normalize(x,market)).filter(Boolean);
 if(!rows.length)throw new Error(market+" 無法辨識官方欄位");
 const dates=[...new Set(rows.map(x=>x.trade_date))].sort();
 const latest=dates[dates.length-1];
 const latestRows=rows.filter(x=>x.trade_date===latest);
 const stockRows=latestRows.filter(x=>stockCodes.has(x.symbol));
 const valid=stockRows.filter(x=>x.close>0&&x.open>0&&x.high>=Math.max(x.open,x.close)&&x.low<=Math.min(x.open,x.close)&&x.volume>=0&&x.turnover!==null);
 return {
  market,trade_date:latest,quote_source_count:latestRows.length,
  official_stock_master_count:stockCodes.size,matched_stock_count:stockRows.length,
  non_stock_excluded_count:latestRows.length-stockRows.length,
  valid_count:valid.length,quality_excluded_count:stockRows.length-valid.length,
  excluded_count:latestRows.length-valid.length,rows:valid
 };
}
module.exports=async function handler(req,res){
 res.setHeader("Cache-Control","s-maxage=300, stale-while-revalidate=60");
 res.setHeader("Access-Control-Allow-Origin","*");
 if(req.method==="OPTIONS"){res.status(204).end();return}
 try{
  const settled=await Promise.allSettled([getMarket("TWSE"),getMarket("TPEX")]);
  const markets={},errors={};
  for(let i=0;i<settled.length;i++){const key=i===0?"TWSE":"TPEX";if(settled[i].status==="fulfilled")markets[key]=settled[i].value;else errors[key]=String(settled[i].reason?.message||settled[i].reason)}
  const all=Object.values(markets).flatMap(x=>x.rows);
  const dateList=Object.values(markets).map(x=>x.trade_date).sort();
  const successCount=Object.keys(markets).length;
  const status=successCount===2?"ok":successCount===1?"partial":"error";
  res.status(all.length?200:502).json({status,collected_at:new Date().toISOString(),trade_date:dateList[dateList.length-1]||null,markets,errors,total_count:all.length,rows:all});
 }catch(e){res.status(500).json({status:"error",error:String(e.message||e)})}
};
