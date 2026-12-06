# 台股波段選股與投資策略研究中心

Taiwan Stock Swing Trading Research Center

## 專案定位
獨立於「台股外資籌碼監測中心」的研究系統。涵蓋上市與上櫃普通股，目標是每週篩選 3–5 檔具中期波段研究價值的候選股；若合格標的不足，不為湊數而降低條件。

## 核心原則
- 100 分透明評分：產業 20、基本面 25、法人籌碼 20、技術價量 20、估值與財務風險 15。
- 上市、上櫃資料分開取得與驗證，再進入統一研究流程。
- 個股資料錯誤、缺漏或無法確認時，該股直接排除；其他股票照常運作，並統計「忽略股數」。
- 不自動下單。研究輸出包含觀察價、進場條件、停損、目標價及風險報酬提示。
- 假突破、高檔派發、趨勢末段列為重要風險辨識項目。

## 目前狀態
目前為 MVP 核心程式骨架。已完成 TWSE／TPEx 官方行情來源、歷史行情擷取與 SQLite 儲存模組；2330（上市）與 3105（上櫃）已完成 2023-05 至 2026-12 的 44 個月、各 876 筆樣本歷史行情，並整合除權息、減資及變更面額三類官方結果來源，已知事件逐筆與前一交易日收盤價核對通過。此為兩檔有限期間樣本驗收，事件歷史完整性仍標記 not_certified。RS 計算已增加硬性認證閘門，未認證個股或基準指數不得進入 RS20／RS60；2026-09-01 至 2026-12-04 的樣本基準指數回補已驗證：上市、上櫃各 64 個共同交易日，價格指數及報酬指數均逐日吻合，缺漏 0、非預期日期 0、失敗 0。此為兩檔樣本交易日驗證，並非全市場交易日曆認證。全市場歷史回補、所有特殊公司行動完整性、完整基本面／法人串接、正式 100 分排名回測及正式部署仍未完成。評分門檻未經歷史驗證，不可視為買進訊號。

## 雲端歷史資料庫
已建立獨立 Supabase Project（Tokyo／PostgreSQL 17），初始 9 張核心資料表與 RLS 已部署並通過安全檢查；第一批 bounded sample 已上雲：2330、3105 各 876 筆日行情、四組指數合計 256 筆，以及兩筆樣本證券主檔；樣本備份與本地 SQLite 還原演練亦已通過。其餘資料集與全市場歷史回補仍待完成。資料庫架構、階段狀態與驗收標準見 [雲端資料庫建置計畫](docs/CLOUD_DATABASE_PLAN.md)。

## 開發與測試
```bash
python -m unittest discover -s tests -v
```

## 目錄
- `src/tw_swing/`：資料品質、指標、來源標準化、SQLite 歷史行情儲存、回補檢查點與評分核心
- `tests/`：核心單元測試
- `supabase/migrations/`：版本化雲端資料庫結構
- `docs/`：資料來源、雲端資料庫與驗證狀態

## 資料來源狀態
詳見 [資料來源狀態](docs/DATA_SOURCE_STATUS.md)。只有在真實取得回應、確認欄位結構、交易日期與筆數後，才可將來源標示為可正式使用。


## 歷史行情回補（需明確執行）

準備 UTF-8 CSV，欄位為 `market,symbol`，市場值使用 `TWSE` 或 `TPEx`。先預覽工作量：

```bash
python scripts/backfill_historical_prices.py --universe universe.csv --start-month 2023-12 --end-month 2026-12 --dry-run
```

確認股票數與月份數後，再執行回補：

```bash
python scripts/backfill_historical_prices.py --universe universe.csv --start-month 2023-12 --end-month 2026-12
```

工具採逐檔逐月、最多 3 次重試，成功後立即寫入 SQLite 並更新 checkpoint；中斷後可沿用同一資料庫與 checkpoint 接續。請先用少量股票測試，不要直接把整份全市場清單當成第一次正式回補。資料仍是未還原價格。


## 建立當日行情觀察清單

先執行官方行情快照，再建立當日觀察清單：

```bash
python scripts/collect_and_rank.py
python scripts/build_observed_universe.py
```

輸出為 `artifacts/observed_universe.json` 與 CSV。此清單只代表當日官方行情快照中出現的四碼普通股候選，不是完整證券主檔；不會把當日未出現的股票推定為下市，也不會猜測產業分類。正式證券主檔及產業分類需另外取得並核驗 TWSE、TPEx 官方來源。


## 開發紀錄與稽核
- [開發工作日誌](docs/WORK_LOG.md)：逐筆 Git commit 與主要驗收證據。
- [資料來源狀態](docs/DATA_SOURCE_STATUS.md)：官方資料來源及欄位驗證紀錄。
- [評分模型稽核](docs/SCORING_MODEL_AUDIT.md)：模型限制與正式化驗收路線。
- [歷史證券主檔與產業有效日期規格](docs/POINT_IN_TIME_SECURITY_MASTER_SPEC.md)：point-in-time 版本與防止前視偏誤規則。


## 專案紀錄制度

**新對話啟動交接規則（正式生效）**：每次開啟新的工作對話，開場必須列出本次對話流水號、前一工作階段最後一份 Session Log 的直接連結、前次完成／未完成狀態，以及本次承接任務。開始實際開發前，先讀取該 Session Log，並核對 Git 分支與最新 commit、PR、GitHub Actions 執行結果及工作目錄／檔案現況；不得只依賴舊摘要或假設前次狀態仍未改變。若找不到前次 Session Log，須明確說明並先補查可用紀錄，不得捏造連結。每次工作階段結束時，新增本次 Session Log、更新 WORK_LOG 索引，並在交接摘要中提供該紀錄的直接連結。

自 2026-12-06 起，採用三層紀錄制度：
1. [Session 工作紀錄](docs/SESSION_LOGS/)：逐次記錄工作階段目標、可驗證操作、變更、測試、錯誤修正及交接事項。
2. [總工作日誌](docs/WORK_LOG.md)：彙整各 Session、主要成果與證據索引。
3. [重大決策紀錄](docs/DECISION_LOG.md)：記錄重大決策、理由、影響及核准狀態。

Git commits、GitHub Actions runs/artifacts、資料庫 migrations 與測試報告作為佐證。成功、失敗及未完成事項均須如實記錄；不得記錄任何 secrets。此制度不宣稱保存模型內部推理或無法查證的臨時操作。
