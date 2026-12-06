# 外資籌碼監測中心整合規格（唯讀）

更新日期：2026-12-06  
適用分支：`develop/mvp-core`  
狀態：來源結構已查核；跨專案即時連線與資料匯入尚未實作。

## 1. 整合目的

波段選股研究中心與外資籌碼監測中心採雙軌獨立開發、資料互補。外資中心提供市場層級的外資籌碼廣度、產業流向及重點個股觀察；研究中心仍以 TWSE／TPEx 官方資料建立完整上市、上櫃普通股母體及個股評分。

本整合採唯讀方式，不共用資料庫寫入權限、不共用服務角色金鑰，也不讓任一中心的故障阻斷另一中心。

## 2. 已查核的外資中心資料結構

Repository：`MikeChou/tw-foreign-flow-center`  
目前主分支：`main`  
資料表：`public.market_daily_snapshots`

欄位：
- `market`：`上市` 或 `上櫃`
- `trade_date`：該市場官方資料日期
- `payload`：該市場的籌碼快照 JSON
- `flow_status`：`available` 或 `empty`
- `quote_status`：行情配對狀態
- `fetched_at`、`created_at`：抓取及建立時間

主鍵為 `(market, trade_date)`。目前 RLS policy 允許 anon/authenticated 角色 SELECT；寫入權限保留給外資中心的 server-side service role。研究中心只應使用唯讀公開權限。

外資中心程式的快照版本為 `snapshotSchemaVersion = 10`，其市場評分版本為 `three-market-equal-v1`。這是外資中心自己的市場方向模型版本，不可當作本研究中心個股 100 分模型的版本。

## 3. payload 能力與限制

已查核 `lib/market.ts`：
- 每市場快照含市場資料日期、股票數、外資淨額、買超／賣超／平盤家數、買超比率、產業彙總、行情配對狀態及未配對清單。
- `topBuys` 與 `topSells` 各自最多保留 100 檔，依估計淨買賣金額（符合行情配對條件時）或淨買賣股數排序。
- `pricedStockCodes` 是已配對行情代碼清單，不含所有個股的完整法人買賣超明細。

**關鍵結論：目前 market_daily_snapshots.payload 不是完整逐股法人資料庫。** 因為買超與賣超清單各最多 100 檔，不能把未出現在清單的股票解讀成淨額為零，也不能單獨用這份 payload 為全市場股票計算法人分數。

## 4. 研究中心的使用規則

允許的第一階段用途：
1. 市場籌碼廣度與上市／上櫃分市場方向，作為市場環境及風險背景。
2. 產業彙總流向，作為產業輪動的輔助證據；須核對產業分類日期及市場口徑。
3. 外資中心 top 100 名單與研究中心官方逐股資料交叉比對，作為候選股解釋及品質稽核，不得當作完整股票母體。

禁止的用途：
- 將未列入 top 100 的個股填成 0 或視為法人中性。
- 將外資中心的市場總分直接併入個股 100 分總分。
- 將上市與上櫃不同資料日期的快照合併成同一交易日觀察。
- 將估計淨買賣金額當成官方成交金額；必須保留估計性質與行情配對狀態。
- 以外資中心的最新產業快照回填歷史日期，造成前視偏誤。

## 5. 匯入前品質閘門

正式建立讀取器前，至少驗證：
- 每筆資料的 `market`、`trade_date`、`fetched_at` 與 payload 內 `asOf` 一致。
- `flow_status` 為 available，且股票數大於零；empty、缺日期或來源不可用均不得補零。
- `quote_status` 僅在 matched 時，才可使用依成交量與收盤價估算的金額欄位。
- 若讀取 `daily_snapshots.payload`，必須檢查 `snapshotSchemaVersion` 與 `scoreModelVersion`；未知版本採 fail-closed。若只讀 `market_daily_snapshots.payload`，目前沒有內嵌版本欄位，須以已驗證欄位契約及固定 fixture 驗證，並保留原始 payload；未來可另提案由外資中心增補 schema version。
- 上市、上櫃分別保存日期與狀態；不以其中一市場日期覆蓋另一市場日期。
- 匯入結果保留 source repository、table、market、trade_date、fetched_at、schema version 及原始 payload hash。

## 6. 實作順序

1. 先完成研究中心官方法人資料逐市場欄位、單位、日期與總額一致性驗收。
2. 建立外資中心唯讀資料契約測試，使用固定 fixture 驗證版本、日期、狀態、top-100 截斷及缺值處理。
3. 確認可用的唯讀 Supabase URL／anon key 設定方式後，才實作唯讀讀取器；不得索取或複製 service role secret。
4. 將市場廣度及產業彙總作為獨立特徵來源，先輸出分析欄位，不立即改動個股評分權重。
5. 完成跨日期與跨市場比對後，再提交整合測試及資料品質報告。

## 7. 本次查核證據與未完成事項

本次已直接查閱外資中心 `README.md`、`supabase/schema.sql`、`lib/market.ts`、`lib/analysis.ts` 及 `app/api/cron/route.ts` 的 GitHub 版本，確認資料表、RLS、版本欄位及 top-100 限制。

尚未執行外資中心 Supabase 的真實 REST 查詢；尚未建立研究中心讀取器；尚未匯入或複製任何外資中心資料；尚未修改任何正式資料庫。此文件不代表跨專案整合已完成。
