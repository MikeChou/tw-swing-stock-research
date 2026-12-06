# 歷史證券主檔與產業分類有效日期規格

更新日期：2026-12-06  
適用分支：`develop/mvp-core`

## 1. 目的

建立上市、上櫃分開驗證、可追溯來源的歷史證券主檔。回測在日期 D 只能使用 D 當日已生效、且有官方證據的證券身分、上市狀態及產業分類。

## 2. 官方來源研究結果

### 2.1 每日公司基本資料

- TWSE 上市公司基本資料：`https://openapi.twse.com.tw/v1/opendata/t187ap03_L`
- TPEx 上櫃公司基本資料：`https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O`
- 政府資料開放平台分別列出「出表日期、公司代號、公司名稱、產業別、上市／上櫃日期」等欄位，更新頻率為每日。
- 這些端點提供的是目前快照。出表日期是資料觀察／出表日期，不是每個欄位的歷史生效日。不能把當前產業分類回填到上市日期或過去年度。

### 2.2 產業分類調整公告

- TWSE「上市公司產業類別劃分暨調整要點」第 5 點規定定期檢視上市公司產業類別，並依公告調整；官方法規頁：<https://twse-regulation.twse.com.tw/tw/law/DOC01.aspx?FLCODE=FL007104&FLNO=5>
- TPEx 會公告調整前後產業類別及實施日期。例如 2026 年 5 月 19 日公告（證櫃監字第 11502011171 號），13 家公司自 2026-06-01 起調整；川寶科技（1595）由電子零組件業調整為半導體業：<https://www.tpex.org.tw/storage/eb_data/11505/11502011171.html>
- 2025 年公告（證櫃監字第 11402010541 號）列出 11 家公司自 2025-06-02 起調整：<https://dsp.tpex.org.tw/web/announcement/announcement_detail.php?content_file=MTE0MDIwMTA1NDEuaHRtbA%3D%3D&content_number=MTE0MDIwMTA1NDE%3D>
- 2024 年公告亦明列 2024-06-03 生效的產業調整案例：<https://www.tpex.org.tw/storage/eb_data/11305/11302010341.html>
- 以上證明 TPEx 歷史公告可用來建立有明確生效日的 point-in-time 分類版本。尚未完成全年度公告的自動蒐集與完整性認證。

### 2.3 上市／上櫃身分與代碼異動

- TWSE 公開終止上市公司資料及市場異動公告可作為退市事件候選來源；例如 OpenAPI 目錄列有 `suspendListingCsvAndHtml`。但仍須逐筆核對公告日期、終止上市生效日及代碼。
- TPEx FAQ 指出，已下櫃公司歷史行情可查詢；若公司已完全撤出資本市場，TPEx 不一定持續提供發行面資料。這表示單靠當前公司主檔無法重建完整歷史 universe。
- 上市／上櫃轉換、合併、代碼變更、暫停／恢復交易及終止上市櫃，必須以各市場公告的實際生效日建事件；公告發布日只能作為 observed_at 的來源證據，不能取代有效日。

## 3. 時間欄位定義

| 欄位 | 定義 | 用途 |
|---|---|---|
| valid_from | 官方證據支持的生效起日 | PIT 篩選 |
| valid_to | 官方證據支持的失效日，採排他端點 | PIT 篩選 |
| source_report_date | 官方資料出表日期 | 證明快照日期 |
| observed_at | 本系統實際取得資料的時間 | 防止回測使用當時尚不可得的資料 |
| effective_date_basis | 生效日期證據種類 | 區分官方生效日、上市日、終止上市日、僅觀察快照 |
| source_endpoint | 官方公告或資料來源 | 稽核 |
| source_payload_sha256 | 原始來源內容雜湊 | 偵測內容變動 |
| raw_payload | 原始公告／資料列 | 重現與人工覆核 |

日期區間採半開區間：`[valid_from, valid_to)`。例如 2026-06-01 生效的新產業分類，在 2026-05-31 不適用、2026-06-01 起適用。

## 4. 資料庫設計

新增 `public.stock_master_history`，與現行 `stock_master` 分工：

- `stock_master`：當前快照及目前研究流程使用的快速查詢表。
- `stock_master_history`：不可變更的歷史證據版本；同一股票可有多筆版本。
- 不覆寫舊版本。修正資料時新增新的來源證據版本，並保留原始 payload、雜湊及取得時間。
- RLS 啟用，不新增 anon/authenticated 公開政策。
- UPDATE／DELETE trigger 阻擋修改與刪除，確保 append-only。

## 5. 嚴格防止前視偏誤

1. `observation_only` 快照的 `valid_from`、`valid_to` 必須為 NULL。
2. point-in-time 查詢忽略 `observation_only`，不允許以資料出表日推測分類生效日。
3. 只有具官方有效日期的事件才可產生 `official_effective_date` 版本。
4. 歷史回測除了檢查 `valid_from <= D < valid_to`，還必須確認該筆證據的 `observed_at` 不晚於當時策略可取得資料的時間；若回測要模擬公告後可交易，需使用實際公告可取得時間而非單純生效日。
5. 同一股票同一日期若出現重疊有效版本，直接報錯，不自行挑選。
6. 沒有官方歷史證據的日期回傳 unknown／not certified，不得以最新主檔補值。

## 6. 本階段程式交付

- `src/tw_swing/security_master_history.py`：民國日期解析、快照 observation-only 正規化、官方產業異動有效日正規化、point-in-time 區間查詢。
- `tests/test_security_master_history.py`：涵蓋日期解析、六碼及七碼民國日期、觀察快照不得倒填、官方生效日案例、半開區間與重疊版本拒絕。
- `supabase/migrations/202612060002_stock_master_history.sql`：新增 append-only 歷史表、索引、RLS 及不可變更 trigger。

## 7. 尚未認證事項

- 尚未自動回補所有年度 TWSE／TPEx 產業異動公告。
- 尚未完整盤點所有上市、上櫃、轉板、下市櫃、代碼異動及合併事件。
- 尚未把歷史主檔匯入 Supabase；本次 migration 僅加入 develop 分支，尚未套用至雲端資料庫。
- 尚未取得歷史每日全市場證券母體，因此不能宣稱已可進行無存活者偏誤的完整歷史回測。
- 尚未對歷史產業分類及每日選股 universe 做全市場覆蓋率認證。

## 8. 驗收標準

- 每筆歷史版本都有來源、雜湊、取得時間及有效日期證據。
- 當前快照不會被錯當成歷史版本。
- 官方公告案例可精確還原生效日前後的產業分類。
- 重疊區間、日期缺漏、未認證歷史資料均 fail-closed。
- CI 測試通過後，才可將程式視為已驗證；migration 需另經使用者核准後才能部署到 Supabase。
