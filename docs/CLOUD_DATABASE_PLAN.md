# 雲端歷史資料庫建置計畫

更新日期：2026-12-06  
規劃基準：台股波段選股與投資策略研究中心產品規格 v1.0

## 1. 目的與決策

本資料庫是研究中心正式歷史資料層，不是另一個選股系統。優先採用 Supabase PostgreSQL，並建立獨立 Supabase Project，與「Mypet」及「tw-foreign-flow-center」分開。初期以 Free 方案為目標；建立前必須確認實際報價、組織及方案，不自動升級付費。

預定 Project 名稱：`tw-swing-stock-research`  
預定區域：`ap-northeast-1`（Tokyo；Supabase 支援區域之一）  
目前狀態：獨立 Supabase Project 已建立並為 ACTIVE_HEALTHY；初始 schema 已部署；2026-12-06 已完成兩檔股票及指數 bounded sample 真實資料上雲與雲端筆數／日期驗證。Project ref：`jtubwbybyzyiyohromgc`。

## 2. 資料流架構

1. TWSE／TPEx 官方來源。
2. GitHub Actions 執行擷取、欄位標準化、資料品質檢查。
3. 先寫入暫存／原始資料層，再以可重跑的 upsert 寫入正式資料表。
4. Supabase PostgreSQL 作為長期歷史資料主庫。
5. SQLite 與定期匯出檔作為可還原的獨立備份，不把 Actions 14 天 artifacts 當永久儲存。
6. 研究模組只讀取通過資料品質與認證閘門的資料。

## 3. 核心資料表規劃

| 資料表 | 主要用途 | 關鍵資料治理要求 |
|---|---|---|
| stock_master | 上市、上櫃證券主檔 | 市場、代碼、證券狀態、有效期間 |
| daily_prices | 個股每日行情 | raw OHLCV、adjusted close、調整因子、來源及交易日 |
| corporate_actions | 除權息、減資、面額變更及其他公司行動 | 事件日期、官方參考價、來源、驗證狀態 |
| corporate_action_audits | 公司行動逐筆稽核 | 核對前收盤價、差異、證據與稽核版本 |
| index_history | 加權及櫃買價格／報酬指數 | 市場、指數代碼、指數類型、交易日、來源 |
| institutional_flows | 外資、投信、自營商 | 買賣超欄位精確映射、來源與公告可得日期 |
| monthly_revenue | 月營收 | 營收月份與實際可取得日期分開保存 |
| financial_statements | 財務報表 | 會計期間、公告日期、修正版本 |
| data_ingestion_runs | 每次資料擷取工作紀錄 | 起訖時間、資料日、筆數、成功／失敗、程式版本 |
| data_quality_checks | 資料品質及完整性結果 | 缺漏、重複、異常、配對及認證狀態 |
| stock_scores / strategy_signals / strategy_performance | 歷史評分、訊號及策略績效 | 模型版本、資料版本、訊號形成日期 |

本表為 v1.0 已規劃資料表的延伸實作藍圖；正式 migration 前仍須對照現有 SQLite schema，避免欄位語意不一致。

## 4. 歷史資料與回測防前視偏誤

所有重要資料至少保留：
- `trade_date` 或資料所屬期間。
- `available_at`：該資料實際可供市場使用的時間；不可用擷取時間代替公告時間。
- `captured_at`：系統實際取得資料的時間。
- `source_endpoint`、原始資料摘要或 payload hash。
- `record_version`／修正版本及資料品質狀態。

公司行動尚未完整涵蓋所有特殊事件前，`event_history_completeness` 不得標為 `certified`。個股或基準指數未通過認證時，RS20／RS60 必須拒絕計算。

## 5. 安全與權限

- 資料表預設不對匿名使用者開放；所有暴露於 Data API 的表必須啟用 RLS。
- GitHub Actions 僅使用 repository/environment secrets 存放資料庫連線資訊。
- service_role／secret key 僅能在伺服器端工作流程使用，不得寫入程式碼、前端或 log。
- 先建立最小權限寫入流程；公開網站若日後需要讀取，只提供經審核的唯讀資料介面。
- 上市／上櫃資料分開驗證，資料缺漏不得補零或猜測。

## 6. 建置與驗收階段

| 階段 | 工作 | 通過標準 |
|---|---|---|
| DB-0 | 確認 Supabase 組織、Project 成本及 Free 方案可用性 | 明確確認組織、區域及費用；未確認不建立 |
| DB-1 | 建立獨立 Project 與安全設定 | **已完成**：Efly Org、Tokyo、PostgreSQL 17、ACTIVE_HEALTHY；組織目前為 Free，未升級付費 |
| DB-2 | 建立版本化 schema／migration | **初始版已完成**：9 張核心資料表；索引、主鍵、檢查約束及 RLS 已驗證；尚待後續 schema 擴充 |
| DB-3 | SQLite 至 PostgreSQL 匯入器 | **已完成第一版並通過 CI**：環境變數取密鑰、批次 upsert／append-only、有限重試；GitHub Actions Secrets 已設定 |
| DB-4 | 小樣本資料驗收 | **已完成 bounded sample 上雲**：2330、3105各 876 筆行情，雲端筆數與日期邊界吻合；四組指數各 64 筆，合計 256 筆，雲端筆數驗證通過。公司行動完整性仍未認證 |
| DB-5 | 備份與還原演練 | **已完成樣本備份與本地還原演練**：匯出三張樣本表至 SQLite；stock_master 2 筆、daily_prices 1,752 筆、index_history_records 256 筆；三表 SHA-256 還原比對全部一致。GitHub artifact 僅短期保存，不視為永久備份 |
| DB-6 | 擴大歷史回補與每日更新 | 先小批次，再全市場；每批有筆數、日期覆蓋及錯誤報告 |

## 7. 成本控制與目前限制

- 初期目標為 Free；不得自動選擇付費方案或啟用付費附加功能。
- Free 專案可能因低活動而暫停，且沒有 Supabase 可下載的自動資料庫備份；因此必須建立外部匯出／SQLite 備份流程。
- GitHub Actions artifacts 目前保留 14 天，只能作短期稽核證據。
- 建立新 Supabase Project 前，須由使用者確認要使用的組織；即使預估為零費用，也先核對工具回報的實際成本。
- 已建立雲端 Project 並部署初始 schema；截至本次更新，已將第一批樣本匯入三張資料表，其餘資料表仍待後續階段回補。

## 8. 當前已驗證資料基礎

- 2330、3105：各 876 筆日行情，44 個月份，2023-05 至 2026-12。
- 2330 已知官方除權息事件 14 筆；3105 已知事件 3 筆；已知事件與前一交易日收盤價核對差異均為 0.00 元。
- 2026-09-01 至 2026-12-04：上市及上櫃各 64 個共同交易日；加權及櫃買價格指數、報酬指數各 64 筆，缺漏日期 0、非預期日期 0、失敗 0。
- 上述指數結果是兩檔樣本證券交易日的 bounded sample 驗證，不等於全市場交易日曆認證。


## 9. 實際建置紀錄（2026-12-06）

- Supabase Project：`tw-swing-stock-research`，組織 `Efly Org`，區域 `ap-northeast-1`，PostgreSQL 17，狀態 `ACTIVE_HEALTHY`。
- 初始 migration：`202612060001_initial_research_schema.sql`（Supabase migration ledger 已記錄 `initial_research_schema`）。
- 已建立資料表：`stock_master`、`daily_prices`、`corporate_action_events`、`adjusted_daily_prices`、`index_history_records`、`institutional_flows`、`monthly_revenue`、`data_ingestion_runs`、`data_quality_checks`。
- 驗證：9 張資料表均啟用 RLS，0 條 anon/authenticated policy；Supabase security/performance/health checks 均回報 complete，warning 以上問題 0。
- 已新增 `src/tw_swing/supabase_store.py`：支援白名單資料表、批次寫入、upsert／append-only、有限重試；密鑰僅從環境變數讀取。
- GitHub Actions 已設定 `SUPABASE_URL` 與 `SUPABASE_SECRET_KEY` secrets；不得讀取、列印或提交金鑰。\n- 已完成第一批真實資料上雲：`stock_master` 2 筆、`daily_prices` 1,752 筆（2330、3105各 876）、`index_history_records` 256 筆（四組指數各 64）。\n- 第一批匯入報告：GitHub Actions run `47642542989`，artifact `15984319355`；資料日期 2023-05-02 至 2026-12-04（個股），指數樣本 2026-09-01 至 2026-12-04。\n- 已新增 `scripts/backup_supabase_sample.py` 與 workflow `.github/workflows/supabase-sample-backup.yml`；2026-12-06 備份／還原演練 run `47644539021` 成功，artifact `15985426734`。
