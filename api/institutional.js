const TWSE_URL = "https://www.twse.com.tw/rwd/zh/fund/T86";
const TPEX_URL = "https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade";
const TWSE_MASTER = "https://openapi.twse.com.tw/v1/opendata/t187ap03_L";
const TPEX_MASTER = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O";

const num = value => {
  if (value === null || value === undefined) return null;
  const s = String(value).trim().replace(/,/g, "");
  if (!s || ["-", "--", "—"].includes(s)) return null;
  const negative = /^\(.*\)$/.test(s);
  const parsed = Number(s.replace(/[()]/g, ""));
  return Number.isFinite(parsed) ? (negative ? -parsed : parsed) : null;
};
const rocDate = iso => {
  const [year, month, day] = iso.split("-");
  return (Number(year) - 1911) + "/" + month + "/" + day;
};
async function fetchJson(url, label) {
  const response = await fetch(url, {headers:{accept:"application/json","user-agent":"Mozilla/5.0 tw-swing-stock-research"},cache:"no-store"});
  if (!response.ok) throw new Error(label + " HTTP " + response.status);
  return response.json();
}
function stockCode(value) {
  const code = String(value || "").trim();
  return /^[1-9]\d{3}$/.test(code) && !(Number(code) >= 9101 && Number(code) <= 9299);
}
function extractTable(payload, market) {
  if (Array.isArray(payload.fields) && Array.isArray(payload.data)) return {fields:payload.fields, rows:payload.data};
  if (Array.isArray(payload.tables)) {
    const table = payload.tables.find(t => Array.isArray(t.fields) && Array.isArray(t.data) && t.data.length);
    if (table) return {fields:table.fields, rows:table.data};
  }
  throw new Error(market + " 回傳格式缺少 fields/data");
}
async function getStockMaster(market) {
  const payload = await fetchJson(market === "TWSE" ? TWSE_MASTER : TPEX_MASTER, market + " 股票主檔");
  if (!Array.isArray(payload)) throw new Error(market + " 股票主檔格式錯誤");
  const codes = payload.map(row => String(row["公司代號"] || row["Code"] || row["SecuritiesCompanyCode"] || "").trim()).filter(stockCode);
  if (!codes.length) throw new Error(market + " 股票主檔無一般股票代號");
  return new Set(codes);
}
function parseTwse(payload, date, stockCodes) {
  const {fields,rows} = extractTable(payload,"TWSE");
  const normalized = fields.map(x => String(x).replace(/\s/g,""));
  const idx = {
    code: normalized.indexOf("證券代號"),
    name: normalized.indexOf("證券名稱"),
    foreign: normalized.indexOf("外陸資買賣超股數(不含外資自營商)"),
    trust: normalized.indexOf("投信買賣超股數"),
    dealer: normalized.indexOf("自營商買賣超股數"),
    total: normalized.indexOf("三大法人買賣超股數")
  };
  if (Object.values(idx).some(i => i < 0)) throw new Error("TWSE T86 必要欄位缺漏：" + fields.join("|"));
  const output = [];
  for (const row of rows) {
    const symbol = String(row[idx.code] || "").trim();
    if (!stockCode(symbol) || !stockCodes.has(symbol)) continue;
    const foreign = num(row[idx.foreign]), trust = num(row[idx.trust]), dealer = num(row[idx.dealer]), total = num(row[idx.total]);
    if ([foreign,trust,dealer,total].some(v => v === null)) continue;
    if (foreign + trust + dealer !== total) continue;
    output.push({market:"TWSE",symbol,name:String(row[idx.name]||"").trim(),trade_date:date,
      foreign_net_shares:foreign,trust_net_shares:trust,dealer_net_shares:dealer,total_net_shares:total,
      source:"TWSE T86 三大法人買賣超日報"});
  }
  return output;
}
function parseTpex(payload,date,stockCodes) {
  const {fields,rows} = extractTable(payload,"TPEx");
  // TPEx dailyTrade repeats identical Buy/Sell/Net headers. Use verified
  // positional groups and accounting identities; never select duplicate labels by name.
  if (fields.length !== 24) throw new Error("TPEx 欄位數不是已驗證的 24 欄，實際為 " + fields.length + "；停止解析以避免欄位錯置");
  const output = [];
  for (const row of rows) {
    if (!Array.isArray(row) || row.length < 24) continue;
    const symbol = String(row[0] || "").trim();
    if (!stockCode(symbol) || !stockCodes.has(symbol)) continue;
    const foreign = num(row[4]);
    const trust = num(row[13]);
    const dealerSelf = num(row[16]);
    const dealerHedge = num(row[19]);
    const dealerReported = num(row[22]);
    const totalReported = num(row[23]);
    if ([foreign,trust,dealerSelf,dealerHedge,dealerReported,totalReported].some(v => v === null)) continue;
    const dealer = dealerSelf + dealerHedge;
    if (dealer !== dealerReported || foreign + trust + dealer !== totalReported) continue;
    output.push({market:"TPEX",symbol,name:String(row[1]||"").trim(),trade_date:date,
      foreign_net_shares:foreign,trust_net_shares:trust,dealer_net_shares:dealer,total_net_shares:totalReported,
      source:"TPEx 三大法人買賣明細（日報）"});
  }
  return output;
}
module.exports = async function handler(req,res) {
  res.setHeader("Cache-Control","s-maxage=900, stale-while-revalidate=300");
  res.setHeader("Access-Control-Allow-Origin","*");
  if (req.method === "OPTIONS") { res.status(204).end(); return; }
  const date = String(req.query?.date || "").replace(/-/g,"");
  if (!/^\d{8}$/.test(date)) { res.status(400).json({status:"error",error:"請提供 date=YYYYMMDD"}); return; }
  const iso = date.slice(0,4)+"-"+date.slice(4,6)+"-"+date.slice(6,8);
  const jobs = await Promise.allSettled([
    (async()=>{const [payload,master]=await Promise.all([fetchJson(TWSE_URL+"?date="+date+"&selectType=ALL&response=json","TWSE T86"),getStockMaster("TWSE")]);return parseTwse(payload,iso,master);})(),
    (async()=>{const [payload,master]=await Promise.all([fetchJson(TPEX_URL+"?type=Daily&sect=EW&date="+encodeURIComponent(rocDate(iso))+"&id=&response=json","TPEx dailyTrade"),getStockMaster("TPEX")]);return parseTpex(payload,iso,master);})()
  ]);
  const markets={},errors={};
  for(let i=0;i<jobs.length;i++){
    const key=i===0?"TWSE":"TPEX";
    if(jobs[i].status==="fulfilled")markets[key]=jobs[i].value;
    else errors[key]=String(jobs[i].reason?.message||jobs[i].reason);
  }
  const rows=Object.values(markets).flat();
  const status=Object.keys(markets).length===2?"ok":Object.keys(markets).length===1?"partial":"error";
  res.status(rows.length?200:502).json({status,trade_date:iso,
    markets:Object.fromEntries(Object.entries(markets).map(([key,value])=>[key,{count:value.length}])),
    errors,total_count:rows.length,rows});
};
