# 2330／3105 穩定基準稽核紀錄

更新日期：2026-12-07  
Project ID：TW-SWING  
工作線：穩定基準版建立與防退步驗收  
狀態：稽核中；尚未認證單一穩定基準 Commit

## 1. 稽核原則

不得因分支名稱、最新提交或 Preview READY 就認定為穩定基準。基準必須同時具備可追溯的程式 Commit、固定資料日期、兩檔股票實際資料、欄位／指標結果、法人資料完整性、CI 證據及同一版本的 Preview 驗收。

本紀錄區分「已知歷史證據」、「候選版本」及「尚未完成的同版本驗收」。未經證明不得把不同分支的功能拼接成一個已驗收版本。

## 2. 已知歷史證據

### 2.1 2330：feature/s0-integrated-delivery

- Commit：`51aaf92ca60b34f6cd204cc55f81ac572382cb99`
- Vercel Deployment：`dpl_2wyKvg3gXUsCkFpCTzeXcJuxhDWR`
- Preview：`https://tw-swing-stock-research-lgoox2rwt-tw-foreign-flow-center.vercel.app`
- Deployment 狀態：READY。
- Session 036 記錄：首頁、行情、法人及歷史 API 實測 HTTP 200；2330 歷史 64 筆、截至 2026-12-04；CI run #816 success。
- Session 037 在同一工作線記錄：2026-12-04 的 2330 技術 13/20、法人 8/20、小計 21/40；3105 技術 13/20、法人 18/20、小計 31/40。這些是 40 分分項，不是正式 100 分總分。
- 限制：Session 037 記錄的最新程式 Commit 為 `beee96d48806cd9567618a8dddf095d6f62a0bd5`，但該 Commit 的新 Preview 部署曾遭 Vercel 402 額度限制；不可將較早的 51aaf92 Preview 說成已包含 beee96d 的 UI 文案。

### 2.2 3105：fix/institutional-history-fallback-3105

- 前一修正 Commit：`63c177c31e16d2199d94b3f4a48dc3600c789eba`。
- 後續正規表示式修正 Commit：`599deec1f178aef8868cba39611a7c65e9db17bb`。
- Vercel Deployment：`dpl_55J7VEo7zT4UzCFY76ZMhAFFJxzK`。
- Preview：`https://tw-swing-stock-research-1j06tangt-tw-foreign-flow-center.vercel.app`
- Deployment 狀態：READY。
- Commit 599deec 修正日期檢查由錯誤的 `/^\\\\d{8}$/` 改為 `/^\\d{8}$/`，使八位數日期字串檢查符合預期。
- 限制：目前取得的證據只有該 Commit diff 與 Vercel READY metadata；尚未取得該 Commit 的 CI run 證據，也未取得 3105 API／畫面欄位同版本實測。因此 READY 不等於 3105 功能驗收通過。

## 3. 目前判定

**尚未認證單一穩定基準版本。**

原因：
1. 2330 的完整歷史驗收與 3105 法人 fallback／日期正規表示式修正目前分屬不同 Commit／分支。
2. 尚未證明 599deec 已整合至 feature/s0-integrated-delivery 的目前 HEAD。
3. 尚未對同一 Commit 執行 2330 與 3105 的固定日期回歸測試。
4. 尚未完成同一 Commit 的 Preview API／UI 驗收。
5. 不得以舊 Preview 的 READY 狀態替代新程式驗收。

## 4. 必須補齊的 Golden Test

固定資料日先採已留存實測的 2026-12-04；若資料來源或交易日定義需變更，須在測試規格中記錄理由。

| 股票 | 市場 | 必測範圍 | 歷史已知參考 |
|---|---|---|---|
| 2330 | TWSE | 歷史行情、MA20／MA60、RSI14、MACD、VR20、法人 5／20 日、日期邊界 | Session 037：技術 13/20、法人 8/20 |
| 3105 | TPEX | 歷史行情、MA20／MA60、RSI14、MACD、VR20、法人 5／20 日、缺少最新單日資料時的 fallback、日期格式驗證 | Session 037：技術 13/20、法人 18/20 |

測試必須驗證：
- 股票代號、交易市場及資料日期配對正確。
- 行情歷史最後日期不得晚於請求日期。
- MA20／MA60、RSI14、MACD、VR20 均使用固定輸入資料重算。
- 法人 5／20 日必須有完整觀察筆數；缺值不得補零。
- 3105 缺少所選行情日法人單筆資料時，fallback 顯示最近可用法人日期，並清楚標示日期不同，不得冒充同日資料。
- 不同市場行情資料日不得混用。
- 同一 Commit 的 CI、Preview API 及 UI 驗收結果需一起存檔。

## 5. 下一步

1. 追查 599deec 的 CI／PR 歸屬及其是否已整合至 S0 工作線。
2. 盤點現有 Node／Python 測試 harness，優先擴充既有測試，不重造測試框架。
3. 建立固定輸入 fixture，對 2330／3105 執行同版本 golden tests。
4. CI 通過後，再取得同一 Commit 的 Preview，逐項驗證 API 與畫面。
5. 完成後才可把該 Commit 標記為穩定基準；此紀錄本身不授權合併 main 或 Production 部署。

## 6. 安全界線

本稽核階段只建立文件與測試證據；不合併 PR、不部署 Production、不修改 Supabase schema／資料、不調整評分權重或策略規則。
