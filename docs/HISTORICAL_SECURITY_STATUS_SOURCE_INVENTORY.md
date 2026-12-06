# 歷史證券身分與交易狀態官方來源盤點

更新日期：2026-12-06  
適用分支：develop/mvp-core  
狀態：來源盤點與擷取規格；尚非完整歷史資料集認證

## 1. 目的與範圍

建立可供 point-in-time 選股及回測使用的歷史證券身分、掛牌狀態與交易狀態證據。上市（TWSE）與上櫃（TPEx）分開擷取、保存原始公告及來源雜湊，不以目前主檔快照倒填過去。

本文件先盤點可直接驗證的官方入口及已知限制；不宣稱已完成所有歷史事件回補。

## 2. 已確認官方入口

| 市場 | 資訊類型 | 官方入口／依據 | 可支持的用途 | 限制 |
|---|---|---|---|---|
| TWSE | 暫停交易 | OpenAPI Swagger：/exchangeReport/TWTAWU | 查詢暫停交易證券資料 | Swagger 顯示端點存在，不等於已驗證完整歷史回應 |
| TWSE | 變更交易方法 | OpenAPI Swagger：/exchangeReport/TWT85U | 查詢變更交易證券資料 | 需實測日期參數、歷史涵蓋及欄位定義 |
| TWSE | 公布處置股票 | OpenAPI Swagger：/announcement/punish | 處置資訊；應與法定交易狀態分開建模 | 處置股票不等於下市或停牌 |
| TPEx | 變更交易、分盤交易、管理股票與停止交易資訊 | https://www.tpex.org.tw/zh-tw/mainboard/trading/info/altered.html | 查詢上櫃交易方式及狀態歷史；頁面標示資料自民國97-04-09起提供，另有民國94年6月至97-04-08查詢入口 | 需測試匯出內容、日期查詢及欄位；「管理股票」需與正式狀態分類區分 |
| TPEx | OpenAPI tpex_cmode | https://www.tpex.org.tw/openapi/ | 官方 OpenAPI 中列有變更交易、分盤交易、管理股票與停止交易資訊 | 無參數 GET 實測 HTTP 200、20 筆（資料日 2026-12-04）；僅為當日快照，不是歷史事件資料 |
| TPEx | OpenAPI tpex_spendi_history | https://www.tpex.org.tw/openapi/ | 官方 OpenAPI 中列有歷史公布暫停／恢復交易股票 | 無參數 GET 實測 HTTP 200、372 筆；樣本 Date 欄位均為民國115年，尚未證明跨年度完整性 |
| TPEx | 市場公告 | 櫃買中心「公告及法規 > 市場公告 > 公告/通函查詢」 | 查找變更交易、停止及恢復交易公告 | 需逐筆保存公告與生效日期 |
| TWSE | 交易制度說明 | https://www.twse.com.tw/zh/products/system/trading.html | 理解暫停／恢復交易執行規則 | 制度說明不是歷史事件清單 |

## 3. 來源驗證依據

### 3.1 TWSE

官方 OpenAPI Swagger 可見以下端點：
- `/exchangeReport/TWTAWU`：集中市場暫停交易證券。
- `/exchangeReport/TWT85U`：集中市場證券變更交易。
- `/announcement/punish`：集中市場公布處置股票。

在完成實際 API 請求、參數測試、歷史日期覆蓋及欄位核對前，這些只列為「官方入口已找到」，不得標記為「歷史資料已驗收」。

TWSE 交易制度頁面說明暫停及恢復交易的執行方式，事件日期與時間應以交易所公告為準。

### 3.2 TPEx

櫃買中心「變更交易、分盤交易、管理股票與停止交易資訊」頁面明示：
- 資料自民國97年4月9日起提供。
- 民國94年6月至97年4月8日資訊另有歷史查詢入口。
- 可查詢資料日期並提供 CSV 匯出。

櫃買中心 OpenAPI Swagger 另列出：
- `tpex_cmode`：上櫃股票變更交易、分盤交易、管理股票與停止交易資訊。
- `tpex_spendi_history`：上櫃歷史公布暫停／恢復交易股票。
- `tpex_spendi_today`：上櫃當日公布暫停／恢復交易股票。

已由 GitHub Actions runner 直接取得 Swagger JSON（HTTP 200，476,923 bytes，SHA-256：05af7755d0d528626c104f7a8ccd7b00c6a0cf228d30bcb4669020e514eb0c7e），並對三個 API 發出 GET。

- `tpex_spendi_history`：HTTP 200，372 筆；欄位含 `Date`、`DateOfSuspendedTrading`、`DateOfResumedTrading`、暫停／恢復時間。此次回應的 `Date` 值為民國115年，尚未證明跨年度歷史覆蓋。
- `tpex_cmode`：HTTP 200，20 筆；欄位含 `AlteredTrading`、`PeriodicTrading`、`ManagedStock`、`MatchingFrequency`、`SuspensionOfTrading`。此次資料日為2026-12-04。
- `tpex_spendi_today`：HTTP 200，但回應為一筆代碼、名稱及狀態欄位皆空白的列；不能視為有效事件。

另從 altered 頁面 JavaScript 確認資料路徑 `/www/zh-tw/afterTrading/chtm`，日期查詢使用 `date` 參數。以 2026-12-04、2025-12-04、2024-12-04、2023-12-04 四個日期值發出 GET，四次皆 HTTP 200，但回應的 `date` 均為 20261204，`totalCount` 均為20；該路徑的日期參數在本次測試中未生效，不可用於歷史回補。

altered 頁面另連結 T89「新增之變更交易證券」查詢頁，頁面標示資料自民國109年4月27日起提供。其候選日期區間路徑本次僅回傳 23 bytes 的 JSON `stat` 欄位，尚未形成可用資料，參數與路由仍待查。

CSV 查詢頁與 OpenAPI 可能是不同資料管線，後續需以同日資料交叉核對。

櫃買中心 FAQ 說明，上櫃公司財報申報後可能依規定調整交易方式，相關公告可由市場公告查詢。此類資訊須以公告內容及實施日期建立事件，不應僅憑現況名單推定歷史狀態。

## 4. 事件分類與資料模型要求

事件至少區分：
1. `listing`：初次上市／上櫃。
2. `transfer_market`：上市與上櫃間轉板。
3. `trading_suspension`：停止／暫停交易。
4. `trading_resumption`：恢復交易。
5. `trading_method_change`：變更交易方法（例如全額交割）。
6. `periodic_call_auction`：分盤／定時撮合交易。
7. `disposition`：處置措施，獨立保存，不可與停牌混為一談。
8. `delisting`：終止上市／上櫃。
9. `symbol_change`：證券代碼變更。
10. `merger_or_cancellation`：合併、消滅或其他證券存續事件。

每筆事件應保存：
- market、symbol、event_type、event_status；
- announcement_date、effective_from、effective_to（若官方明確提供）；
- source_title、source_url、source_endpoint；
- source_published_at、observed_at；
- raw_payload、source_payload_sha256；
- parser_version、verification_status、review_note。

公告日、資料擷取日與生效日必須分欄。缺乏官方明確生效日者，不得自行推定；應標示待人工核實或 observation-only。

## 5. 擷取與驗收流程

1. 先取得頁面或 API 的真實回應及 CSV／JSON 原始檔。
2. 保存原始檔、擷取時間、來源網址及 SHA-256。
3. 建立市場別 parser；必要欄位缺漏時整筆拒絕，不猜測欄位。
4. 日期解析同時支援民國及西元格式，但需以 fixture 驗證。
5. 將公告日期與生效日期分開解析。
6. 以公告編號、證券代碼、事件類型及生效日建立去重鍵；保留來源原始證據。
7. 以人工抽樣回查官方公告，檢查 parser 輸出。
8. 產出每年筆數、代碼覆蓋、日期範圍、未解析公告及重複事件報告。
9. 完成歷史期間及來源完整性評估前，整體狀態維持 `not_certified`。

## 6. 明確排除的錯誤推論

- 當前主檔不存在某股票，不代表它在所有過去日期均不存在。
- 某日沒有行情，不代表下市；可能是無成交、暫停交易或資料缺漏。
- 處置股票不等於停止交易。
- 變更交易方法不等於終止上市／上櫃。
- 公告日期不必然等於生效日期。
- 單一官方查詢頁面可查，不代表該來源涵蓋所有事件類型及全部歷史期間。
- Swagger 列有名為 history 的操作，不等於其回溯期間已通過跨年度驗證。

## 7. 下一步工程工作

- TPEx：繼續解析 T89 日期區間查詢頁的請求參數與 CSV 下載機制；本次候選 `trading/cmode` 路徑僅回傳 stat-only JSON，不能使用。
- TPEx：下載 altered 頁面 CSV，建立跨年度樣本，確認資料欄位及歷史期間；再與 OpenAPI 及公告頁交叉核對。
- TWSE：對 TWTAWU、TWT85U 及公告查詢入口執行真實 API／網頁回應探測，確認日期參數、欄位及歷史涵蓋。
- 建立事件 parser fixtures 與 dry-run 報告，先不寫入 Supabase。
- 歷史上市／上櫃、轉板、代碼異動及下市事件需另行建立來源矩陣，不以交易狀態頁面替代。
- 正式資料回補及雲端 migration 前，先提交測試證據與完整性報告。

## 8. 來源

- TWSE OpenAPI Swagger：https://openapi.twse.com.tw/
- TWSE 交易制度介紹：https://www.twse.com.tw/zh/products/system/trading.html
- TPEx OpenAPI Swagger：https://www.tpex.org.tw/openapi/
- TPEx 變更交易、分盤交易、管理股票與停止交易資訊：https://www.tpex.org.tw/zh-tw/mainboard/trading/info/altered.html
- TPEx 常見問題：https://www.tpex.org.tw/zh-tw/about/company/faq.html
