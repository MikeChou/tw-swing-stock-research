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
目前為 MVP 核心程式骨架。已完成基本指標、資料列品質排除、初步評分與單元測試；已完成 TWSE／TPEx 最新行情快照實際連線與首輪行情觀察排名；已建立 SQLite 歷史行情儲存模組與資料品質驗證；尚未完成全市場 60 日以上歷史資料回補、公司行動還原、完整基本面／法人串接、正式 100 分排名回測或正式部署。評分門檻仍屬初稿，未經歷史驗證，不可視為買進訊號。

## 開發與測試
```bash
python -m unittest discover -s tests -v
```

## 目錄
- `src/tw_swing/`：資料品質、指標、來源標準化、SQLite 歷史行情儲存、回補檢查點與評分核心
- `tests/`：核心單元測試
- `docs/`：資料來源與驗證狀態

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
