# 台股波段選股與投資策略研究中心｜開發工作日誌

更新日期：2026-12-06  
紀錄分支：`develop/mvp-core`  
用途：保存可追溯的開發工作、修正、測試與交付證據，作為專案延續及驗收依據。

## 1. 紀錄原則與範圍

本日誌以 Git commit 歷史作為逐項工作紀錄的主要依據。每一筆 commit 都保留日期、短 SHA 與提交訊息；完整差異可由 GitHub commit 頁面查看。測試及雲端作業另以 GitHub Actions run、artifact 與專題文件交叉佐證。

本日誌不宣稱逐字保存每一次終端機命令、臨時研究思路或未提交的草稿。未形成 commit、workflow run 或文件證據的臨時操作，可能無法事後完整還原。未來每個有意義工作單位應留下 commit；每次重要測試應留下 run/artifact；重大決策另記於決策紀錄。

## 2. 目前主要專題文件

- `README.md`：產品定位、核心原則、目前狀態及使用方式。
- `docs/DATA_SOURCE_STATUS.md`：官方資料來源探勘、欄位驗證、歷史資料擷取與品質紀錄。
- `docs/CLOUD_DATABASE_PLAN.md`：Supabase 架構、資料表、階段、備份與安全規劃。
- `docs/SCORING_MODEL_AUDIT.md`：評分模型稽核、資料限制及正式化路線。
- `docs/PEER_COMPARISON_SPEC.md`：同儕比較規格。

## 3. 目前已知重要驗收證據

- Supabase 第一批樣本資料上雲：Actions run [47642542989](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47642542989)；2330、3105 各 876 筆行情，四組指數各 64 筆，另有兩筆樣本主檔。
- Supabase 樣本備份與本地 SQLite 還原演練：[run 47644539021](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47644539021)；三張表的筆數及 SHA-256 還原比對通過。
- 最近一次 CI 修正後成功：[run 47644775051](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47644775051)。
- 正式分支保護：本專案尚未授權合併 PR 或部署 Production；PR 仍依使用者核准流程處理。

## 4. Git 逐項工作紀錄

以下按最新提交至較早提交排列。Git commit 是實際程式／文件變更的主要稽核線索；點選短 SHA 可在 GitHub repository 中查閱完整提交差異。

| 提交時間（UTC） | Commit | 工作內容 |
|---|---|---|
| 2026-12-06 11:37:05 UTC | `48c29a44` | Remove premature cloud job until security master importer is correctly staged |
| 2026-12-06 11:36:02 UTC | `e402e685` | Add gated cloud master refresh and backup restore verification to CI |
| 2026-12-06 11:35:26 UTC | `4fa4b198` | Record successful Supabase sample backup and restore drill |
| 2026-12-06 11:34:29 UTC | `ba81715e` | Fix backup pagination to use PostgREST offset query |
| 2026-12-06 11:34:14 UTC | `4d83bf6c` | Correct cloud database phase status after verified sample ingestion |
| 2026-12-06 11:33:53 UTC | `f4ea49a1` | Run sample backup and restore verification on workflow changes |
| 2026-12-06 11:33:45 UTC | `769fc89c` | Record successful Supabase sample ingestion and backup drill readiness |
| 2026-12-06 11:33:35 UTC | `579643c9` | Use stable PostgREST pagination without invalid order expression |
| 2026-12-06 11:33:26 UTC | `e55fc799` | Add manual Supabase sample backup and restore drill |
| 2026-12-06 11:33:23 UTC | `e0804208` | Add Supabase sample backup export and SQLite restore verification |
| 2026-12-06 11:12:14 UTC | `f1fa77b4` | Fix sample ingestion schema mapping and verify stock master |
| 2026-12-06 11:12:01 UTC | `d4a7916e` | Add staged Supabase sample history ingestion workflow |
| 2026-12-06 11:11:58 UTC | `f40fd33a` | Add bounded Supabase sample history ingestion and verification |
| 2026-12-06 10:46:06 UTC | `9c32efd3` | docs(db): document live Supabase database foundation |
| 2026-12-06 10:46:03 UTC | `4355018b` | docs(db): record Supabase project and schema rollout status |
| 2026-12-06 10:45:50 UTC | `a7b07ead` | test(db): add source path for unittest discovery |
| 2026-12-06 10:45:45 UTC | `55c60ed3` | test(db): cover Supabase writer batching and safety |
| 2026-12-06 10:45:42 UTC | `0bd627d0` | feat(db): add secure idempotent Supabase REST writer |
| 2026-12-06 10:44:26 UTC | `c816ef1c` | feat(db): add initial private research database schema |
| 2026-12-06 10:41:45 UTC | `01950254` | docs: record successful 64-session benchmark sample validation |
| 2026-12-06 10:41:36 UTC | `49cf55f0` | docs: define cloud historical database rollout plan |
| 2026-12-06 10:33:23 UTC | `dc35c0ea` | docs: record explicit-session benchmark backfill stage |
| 2026-12-06 10:32:18 UTC | `0a50e163` | docs: refresh MVP status with audited sample histories and RS gate |
| 2026-12-06 10:31:31 UTC | `70a90545` | fix: create artifact directory before benchmark workflow tee |
| 2026-12-06 10:31:24 UTC | `0ab51e40` | ci: add sample benchmark history backfill workflow |
| 2026-12-06 10:31:21 UTC | `d7bcf9ea` | feat: backfill 61+ exact benchmark sessions for sample securities |
| 2026-12-06 10:31:08 UTC | `1a288387` | test: verify benchmark backfill uses explicit exchange session dates |
| 2026-12-06 10:31:00 UTC | `147f188b` | feat: backfill benchmark indexes using verified market session dates |
| 2026-12-06 10:30:30 UTC | `21a78b12` | docs: record TWSE 2330 three-source adjusted history audit |
| 2026-12-06 10:30:03 UTC | `bb645dad` | docs: record TPEx 3105 three-source adjusted history audit |
| 2026-12-06 10:29:32 UTC | `0c7dd4ee` | docs: record official reduction and par-value event sources |
| 2026-12-06 10:29:19 UTC | `a7f2f00d` | feat: include TWSE par-value change events in adjusted history audit |
| 2026-12-06 10:29:13 UTC | `b0e6efd7` | test: verify official TWSE par-value change parser |
| 2026-12-06 10:29:07 UTC | `f88119ee` | feat: parse official TWSE par-value change results |
| 2026-12-06 10:28:39 UTC | `a59f392f` | feat: include TPEx par-value change events in adjusted history audit |
| 2026-12-06 10:28:27 UTC | `6f3e8c37` | test: store official par-value change event type |
| 2026-12-06 10:28:21 UTC | `836a28ee` | test: verify par-value change backward adjustment factor |
| 2026-12-06 10:28:16 UTC | `502ce4cc` | test: verify official TPEx par-value change parser |
| 2026-12-06 10:28:09 UTC | `72075422` | feat: allow official par-value change events in adjusted prices |
| 2026-12-06 10:28:06 UTC | `0f900900` | feat: allow official par-value change events in adjusted prices |
| 2026-12-06 10:28:03 UTC | `6739e5f3` | feat: allow official par-value change events in adjusted prices |
| 2026-12-06 10:27:57 UTC | `dc45518f` | feat: parse official TPEx par-value change results |
| 2026-12-06 10:27:49 UTC | `13654403` | research: test alternate official TWSE par-value change result paths |
| 2026-12-06 10:27:17 UTC | `a929fd70` | fix: correct multiline retry wrapper syntax in audit scripts |
| 2026-12-06 10:27:14 UTC | `3996603a` | fix: correct multiline retry wrapper syntax in audit scripts |
| 2026-12-06 10:27:06 UTC | `71eef82f` | fix: retry transient TPEx history audit transport errors |
| 2026-12-06 10:27:00 UTC | `ad101f9a` | fix: retry transient TWSE history audit transport errors |
| 2026-12-06 10:26:55 UTC | `da7a7762` | test: verify transient transport retry and fail-fast validation |
| 2026-12-06 10:26:49 UTC | `742343f1` | feat: add bounded retry for transient official data transport failures |
| 2026-12-06 10:26:12 UTC | `59f0cafb` | research: probe official TWSE and TPEx par-value change result sources |
| 2026-12-06 10:25:47 UTC | `b224d147` | fix: propagate source probe script failures through tee |
| 2026-12-06 10:25:37 UTC | `c7cabc8b` | fix: fail corporate action audit workflow when script errors |
| 2026-12-06 10:25:33 UTC | `181f437b` | fix: fail corporate action audit workflow when script errors |
| 2026-12-06 10:25:00 UTC | `0a3ea7f7` | fix: normalize slash-form ROC dates in TWSE reduction results |
| 2026-12-06 10:24:30 UTC | `e40e45c0` | feat: include official TPEx capital reductions in adjusted history audit |
| 2026-12-06 10:24:24 UTC | `fdccfeed` | feat: include official TWSE capital reductions in adjusted history audit |
| 2026-12-06 10:24:11 UTC | `ca0ac888` | test: allow separate event types on one effective date |
| 2026-12-06 10:24:05 UTC | `96f33cef` | fix: allow distinct corporate action types on the same date |
| 2026-12-06 10:23:51 UTC | `f3cab3c7` | test: verify capital reduction backward adjustment factor |
| 2026-12-06 10:23:45 UTC | `0703da97` | test: verify official capital reduction parsers |
| 2026-12-06 10:23:37 UTC | `e3d4b143` | feat: allow official capital reduction events in adjusted history |
| 2026-12-06 10:23:32 UTC | `322552f8` | feat: support official capital reduction adjustment factors |
| 2026-12-06 10:23:27 UTC | `339b59fd` | feat: parse official TWSE and TPEx capital reduction results |
| 2026-12-06 10:22:36 UTC | `b1cdd289` | docs: record strict RS history certification gate |
| 2026-12-06 10:22:10 UTC | `da4bb981` | ci: add official special corporate action source probe |
| 2026-12-06 10:22:07 UTC | `ea7df416` | research: probe official capital reduction and split result endpoints |
| 2026-12-06 10:21:31 UTC | `3f8b1a49` | docs: record successful multi-year 2330 and 3105 audits |
| 2026-12-06 10:20:48 UTC | `0990980f` | test: align invalid price assertions with parser validation |
| 2026-12-06 10:20:32 UTC | `68f02143` | test: require certified histories before RS calculation |
| 2026-12-06 10:20:29 UTC | `cf451ca1` | fix: block RS on uncertified corporate action or benchmark history |
| 2026-12-06 10:19:58 UTC | `a6b212b8` | test: cover invalid TWSE corporate action prices |
| 2026-12-06 10:19:53 UTC | `5f745a6d` | fix: reject non-positive TWSE official corporate action prices |
| 2026-12-06 10:19:31 UTC | `1f6b55e1` | docs: record multi-year corporate action audit stage |
| 2026-12-06 10:19:09 UTC | `df2c5d87` | feat: expand TPEx 3105 corporate action audit to full monthly history |
| 2026-12-06 10:19:06 UTC | `4e467d31` | feat: expand TWSE 2330 corporate action audit to full monthly history |
| 2026-12-06 10:18:40 UTC | `20b6b688` | test: cover corporate action history audit helpers |
| 2026-12-06 10:18:37 UTC | `fcefef9c` | feat: add reusable full-period corporate action audit helpers |
| 2026-12-06 10:14:55 UTC | `97553647` | docs: add swing scoring model audit and validation roadmap |
| 2026-12-06 10:10:56 UTC | `d3e0711f` | docs: record verified TPEx 3105 corporate action audit |
| 2026-12-06 10:10:15 UTC | `50678c90` | ci: trigger TPEx corporate action sample audit |
| 2026-12-06 10:09:53 UTC | `aab4c63d` | ci: add TPEx corporate action audit workflow |
| 2026-12-06 10:09:51 UTC | `e71969ce` | test: add TPEx 3105 official corporate action audit |
| 2026-12-06 10:08:57 UTC | `0844be98` | test: extend TPEx corporate action audit window |
| 2026-12-06 10:08:22 UTC | `d49932f2` | test: expose TPEx 3105 historical corporate action rows |
| 2026-12-06 10:08:12 UTC | `cb9c1d63` | test: cover official TPEx corporate action parser |
| 2026-12-06 10:07:56 UTC | `4c26ded9` | feat: parse official TPEx ex-right result records |
| 2026-12-06 10:06:58 UTC | `0f2a4b14` | test: probe historical TPEx ex-dividend result endpoint |
| 2026-12-06 10:06:39 UTC | `3a4411cc` | docs: record historical benchmark index smoke result |
| 2026-12-06 10:05:57 UTC | `ddae880c` | test: verify historical benchmark index retrieval |
| 2026-12-06 10:05:50 UTC | `b4b69d9d` | docs: record verified TWSE 2330 corporate action audit |
| 2026-12-06 10:05:19 UTC | `d9be138b` | ci: add TWSE corporate action audit workflow |
| 2026-12-06 10:05:15 UTC | `4ef93604` | test: add bounded TWSE 2330 corporate action audit |
| 2026-12-06 10:04:24 UTC | `bfef8bbc` | test: probe historical TWSE corporate action results |
| 2026-12-06 09:59:08 UTC | `2ab9a2c9` | docs: record extended historical archive smoke results |
| 2026-12-06 09:58:08 UTC | `3af33eb9` | test: extend historical archive smoke through 2024-03 |
| 2026-12-06 09:51:22 UTC | `cba663f9` | Record verified 2023 archive backfill evidence |
| 2026-12-06 09:50:19 UTC | `df62d2cd` | Add 2023 archive history smoke for listed and OTC samples |
| 2026-12-06 09:49:26 UTC | `fc83a3d2` | Add rate-limited small-batch security history smoke |
| 2026-12-06 09:48:58 UTC | `c576f421` | Add total-return benchmark coverage readiness audit |
| 2026-12-06 09:47:47 UTC | `29ae3702` | Set safe default dates for push-triggered index smoke |

## 5. 後續工作日誌維護規則

1. 每個可獨立驗收的工作單位完成後，先提交 Git commit，再更新本日誌。
2. 日誌至少記錄：目的、實際變更、測試命令／workflow、測試結果、run/artifact、未解決問題及下一步。
3. 失敗的測試也要記錄，不得只保留成功結果；修正後以新紀錄連結原失敗紀錄。
4. 資料庫異動須記錄 migration、資料筆數、日期範圍、資料來源、品質檢查及備份狀態。
5. 重大決策、權重調整、資料定義變更另記錄於決策紀錄，不以 commit message 取代決策理由。
6. 不將「程式已寫」、「CI 通過」、「資料已上雲」、「已部署」混為同一狀態。
7. 每次重要交付前，核對本日誌、README、資料來源狀態與雲端資料庫計畫的一致性。

## 6. 目前紀錄完整性聲明

截至 2026-12-06，本文件已匯入目前 `develop/mvp-core` 分支可取得的最近 100 筆 Git commits。這是可追溯的版本工作紀錄，不等同於逐分鐘、逐命令的完整操作錄影。後續會持續追加，不覆蓋舊紀錄。


## 7. Session 工作階段索引

本節索引依三層紀錄制度建立的逐次 Session 紀錄。每個 Session 文件保存該階段目標、執行過程、檔案變更、測試／失敗證據、未完成事項及下一步。

| Session | 日期 | 主題 | 紀錄 |
|---|---|---|---|
| 023 | 2026-12-07 | Preview 環境設定補齊與 CI 觸發修正 | [Session 023](SESSION_LOGS/2026-12-07-session-023.md) |
|---|---|---|---|
| 022 | 2026-12-07 | Preview 個股明細異常診斷與技術指標缺值修正 | [Session 022](SESSION_LOGS/2026-12-07-session-022.md) |\n| 021 | 2026-12-07 | Supabase 法人讀取閘門、20 日快照回補與 Inst5／Inst20 驗證 | [Session 021](SESSION_LOGS/2026-12-07-session-021.md) |
| 020 | 2026-12-07 | 法人快照實際上雲與 TPEx 3105 公司行動稽核 | [Session 020](SESSION_LOGS/2026-12-07-session-020.md) |
| 014 | 2026-12-07 | 上市上櫃真實行情接入與主檔過濾驗證 | [Session 014](SESSION_LOGS/2026-12-07-session-014.md) |
| 013 | 2026-12-07 | 第一版可操作選股介面 | [Session 013](SESSION_LOGS/2026-12-07-session-013.md) |
| 001 | 2026-12-06 | 建立三層紀錄制度及重大決策紀錄 | [Session 001](SESSION_LOGS/2026-12-06-session-001.md) |

## 8. 三層紀錄制度（2026-12-06 起生效）

1. **Session 紀錄**：每次工作階段結束時新增 `docs/SESSION_LOGS/YYYY-MM-DD-session-NNN.md`，記錄可觀察、可驗證的工作過程。
2. **總工作日誌**：本文件追加 Session 索引、主要成果及證據連結，不覆蓋舊紀錄。
3. **重大決策紀錄**：於 [DECISION_LOG.md](DECISION_LOG.md) 保存決策、理由、影響、核准狀態及檢討條件。

Git commit、Actions runs、artifacts、migration 與測試報告作為佐證。成功、失敗、除錯、回退及未完成事項均須如實記錄。不得將 secrets 寫入紀錄；不宣稱逐字保存模型內部推理或無法查證的臨時操作。


## 9. 新增共同規範：新對話啟動交接（2026-12-06）

- 使用者已明確核准 DEC-003：每次新工作對話開場，必須提供本次流水號、前一工作階段最後一份 Session Log 直接連結、前次完成／未完成摘要及本次承接任務。
- 開工前須重新核對前次 Session、最新 Git 分支與 commit、PR、Actions 結果及實際檔案狀態；不得只依賴記憶摘要。
- 若前次 Session 無法取得，明確揭露並查找索引，不得虛構連結。
- 每次工作結束更新 Session 與本日誌，將本次 Session 連結留給下一個新對話。
- 規範已同步至 README 與 DECISION_LOG；本次操作證據與驗收結果見 Session 001 的追加紀錄及後續 commit。

## 10. Session 002｜法人籌碼資料總額一致性品質閘門（2026-12-06）

- Session 紀錄：[Session 002](SESSION_LOGS/2026-12-06-session-002.md)。
- 依官方覆蓋 artifact（run `47648948223`，資料日 2026-12-04）核對上市法人 1,343 列、上櫃法人 889 列；兩市場樣本外資、投信、自營商分項加總均與官方三大法人總額一致。
- 月營收上市 1,091 列（1,087 usable）、上櫃 898 列（893 usable）；9 檔缺年增率者維持排除，不補零。資料仍僅為最新一期快照，不具備歷史 point-in-time 可用性。
- 新增法人資料總額一致性閘門：分項或官方總額缺漏、或合計差異超過 1 股時，該檔標記 unusable 並記錄 quality_issue。
- 程式 commit：`7bc99987bd1aa589631005e437deb8bb6890c3db`；測試 commit：`84d9cb47d37b06cda5807118b34bdeb753a1ac3b`；資料來源文件 commit：`9132571d50bc7e876c48a7c8f9869963bfa65a5d`；Session commit：`86c156f7289adeb650dab5a97a4a55492af7b0ef`。
- CI 單元測試 run `47651626033` 成功。法人／月營收 workflow run `47651626071` 的資料擷取與 artifact 上傳步驟成功，最終狀態待回讀；行情快照 run `47651625995` 當時仍在執行。
- PR #1 維持 Draft／Open，未合併、未部署 Production。

### Session 002 最終驗收補記

- 官方法人／月營收覆蓋 run `47651626071` 成功；artifact `15988004099` 已實際下載檢查。TWSE 1,343 列及 TPEx 889 列法人資料全數 usable、reconciled，最大分項加總差異均為 0 股。
- 新增總額核對後的官方行情快照 run `47651625995` 及法人覆蓋 run `47651626071` 均成功；後續最新文件提交觸發的對應官方工作流程當時仍在執行，未列為已成功。
- 最新文件提交前 CI run `47651697961` 成功；PR 事件 CI run `47651701610` 測試步驟成功。
- PR #1 仍 Draft／Open／未合併；GitHub 當時回報 mergeable=false，故不進行合併。
- Session 002 最終驗收補記已同步至 [Session 002](SESSION_LOGS/2026-12-06-session-002.md)。

## 11. Session 003｜全市場證券主檔與產業分類品質補強（2026-12-06）

- Session：[Session 003](SESSION_LOGS/2026-12-06-session-003.md)。
- 產業代碼單位數字補零、產業代碼覆蓋率與產業名稱映射率分開統計，未知代碼明確列出；分類完整必須每筆代碼及名稱均可確認。
- 行情候選清單改以四碼行情候選命名，並將 instrument_type 明確標記 unclassified，避免把四碼候選當成已認證普通股。
- Security master live smoke 改為單次擷取、匯出 JSON/CSV 快照 artifact，並記錄分類未知及歷史有效日期限制。
- 修改：`security_master.py`、`test_security_master.py`、`smoke_security_master.py`、`security-master-smoke.yml`、`universe.py`、`test_universe.py`、`DATA_SOURCE_STATUS.md`。
- 程式與測試已提交；最新 Actions 最終狀態待回讀。PR #1 維持 Draft／Open，未合併、未部署。

- 補強 CI：將官方主檔即時 API 驗收接入既有 PR CI，避免僅存在於 feature branch 的獨立 workflow 無法觸發而形成假驗收；待 PR CI 兩個 jobs 及 artifact 完成後記錄結果。

- Session 003 延伸：完成官方證券種類編碼規則研究及分類器第一版，涵蓋普通股、TDR、特別股、ETF、受益憑證、權證；未知格式維持 unclassified。TWSE 主檔產業代碼 91 的 10 列實際均為 DR/TDR，已改為保留來源原碼但不納入產業代碼。
- 基準 live 主檔 run `47652737093` 成功（TWSE 1,098 列、TPEx 900 列，artifact `15988768926`）；該 artifact 是分類器擴充前快照，不能作為新版分類器驗收。新 classifier 等最新 CI/live smoke 結果。

### Session 003 最終驗收補記

- 最新驗收 artifact `15989207744`：TWSE 1,098 主檔（普通股 1,088、TDR 10），TPEx 900 主檔（普通股 900）；產業分類適用資料兩市場皆 100% 映射。
- 2026-12-04 verified ordinary-share universe：上市 1,080、上櫃 865，合計 1,945 檔。已分別列出主檔無有效行情、行情未能確認為普通股及 OHLCV 無效的排除筆數。
- CI run `47653608450` 的 tests 與 live security-master job 成功；PR CI run `47653613530` 的 tests 與 live-security-master 兩個 jobs 成功，158 tests passed。
- 本次仍未合併 PR #1、未部署 Production。
- Session：[Session 003](SESSION_LOGS/2026-12-06-session-003.md)。

## 2026-12-06｜Session 004：歷史證券主檔與產業有效日期

- Session：`docs/SESSION_LOGS/2026-12-06-session-004.md`
- 官方來源研究與 point-in-time 規格：`docs/POINT_IN_TIME_SECURITY_MASTER_SPEC.md`
- 新增 migration：`supabase/migrations/202612060002_stock_master_history.sql`（僅 develop，未套用雲端）
- 新增模組：`src/tw_swing/security_master_history.py`
- 新增測試：`tests/test_security_master_history.py`
- PR #1：仍 Draft/Open；head `f8217c32`；CI run 47655174163 執行中，尚待最終結果。
- 未合併、未部署、未對 Supabase 執行 migration。


## 2026-12-06｜Session 005：歷史證券交易狀態來源盤點

- Session：[Session 005](SESSION_LOGS/2026-12-06-session-005.md)。
- 新增 `docs/HISTORICAL_SECURITY_STATUS_SOURCE_INVENTORY.md`，盤點 TWSE 暫停交易（TWTAWU）、變更交易（TWT85U）、處置公告，以及 TPEx 變更交易／分盤／管理股票／停止交易歷史查詢入口。
- TPEx 官方頁面標示資料自民國97-04-09起提供，民國94年6月至97-04-08另有歷史查詢入口，並提供 CSV 匯出。
- 明確區分停牌、恢復交易、變更交易方法、分盤交易、處置、下市、轉板及代碼異動；公告日、擷取日、生效日分欄。
- 新增來源盤點文件 commit：`7a8db0584be26d9ac0f4b79fee9f35921ab95bfa`；Session 005 commit：`41c60a3e454ec3416e69283c8f3085b1f4f404c8`。
- 新文件 push 觸發 Official Fundamental and Institutional Coverage run `47661744453`，查詢時 queued；未宣稱成功。
- 最新分支 head／PR head 尚未能交叉確認；前次 SHA `ec6ceb2` 對應 CI run `47655343637` 成功，但不代表最新 head CI。
- PR #1 維持 Draft/Open，未合併；未部署 Production；未執行 Supabase migration。
- 下一步：實測 TWSE API 參數與歷史回應、下載 TPEx CSV 建立跨年度 fixtures，再開發 parser 與 dry-run 品質報告。


## 2026-12-06｜Session 006：TPEx 歷史交易狀態 API 與 CSV 來源驗證

- Session：[Session 006](SESSION_LOGS/2026-12-06-session-006.md)。
- 重新核對 PR #1 最新 head：`e69bd8f1abcb4d1d9367b3cfe2a9b2231756e512`；PR 仍 Draft/Open、未合併，mergeable=false。
- Session 005 commit `41c60a3e454ec3416e69283c8f3085b1f4f404c8` 對應的 CI run `47661777204`、Official Fundamental and Institutional Coverage run `47661777147`、Official Market Snapshot run `47661777208` 均 completed/success。
- 官方 TPEx OpenAPI Swagger 目錄新增確認操作名稱：`tpex_cmode`（變更交易／分盤／管理股票／停止交易）、`tpex_spendi_history`（歷史暫停／恢復交易）、`tpex_spendi_today`（當日暫停／恢復交易）。尚未取得 schema 參數或真實 payload，不宣稱 API 已測通。
- altered 官方查詢頁仍確認提供資料日期查詢與 CSV 匯出，資料自民國97-04-09起提供，民國94年6月至97-04-08另有歷史查詢入口。
- 更新 `docs/HISTORICAL_SECURITY_STATUS_SOURCE_INVENTORY.md`，commit `258a454f6046389a50eb395e449a4d7912bc4b47`；新增 Session 006，commit `8163a4addaddfe692f9edd6acab394aebb8d9066`。
- 本環境無法直接讀取 TPEx Swagger JSON，容器亦無法解析 TPEx 主機 DNS；因此本次未下載 CSV、未直接呼叫 API、未新增 parser 或測試。下一步應先透過 GitHub Actions runner 執行唯讀 GET 探測，保存 HTTP status、content-type、日期範圍、欄位與 SHA-256 artifact，再進入 parser 開發。
- PR #1 未合併；Production 未部署；Supabase migration 未執行。


## 2026-12-06｜Session 006：TPEx 歷史交易狀態 API 與 CSV 來源驗證（實測補記）

- Session：[Session 006](SESSION_LOGS/2026-12-06-session-006.md)。
- 新增唯讀探測程式 `scripts/probe_tpex_market_status_sources.py` 及 workflow `.github/workflows/tpex-market-status-source-probe.yml`；只執行公開 GET，不送出表單、不寫入資料庫。
- 最新 probe run `47663251153` 成功；artifact `15993910332`，SHA-256 `61bc54cfc8fc79d5d1ece4088e8b5de470d1d516ab147f3178c06b76841c4700`，保留至 2026-12-20。
- 官方 Swagger JSON HTTP 200，476,923 bytes；`tpex_spendi_history` 回傳372筆且本次 Date 欄位均為民國115年；`tpex_cmode` 回傳20筆、資料日2026-12-04；`tpex_spendi_today` 回傳一筆空白列。
- altered 頁面實際資料路徑 `/www/zh-tw/afterTrading/chtm` 的 date 參數經 2026、2025、2024、2023 四個年度測試均回傳同一個 2026-12-04、20筆資料，故該路徑本次未證明支援歷史日期查詢。
- T89「新增之變更交易證券」頁面標示自民國109-04-27起提供；本次候選日期區間路徑只回傳 stat-only JSON，尚未取得有效資料。
- 更新來源盤點文件 commit：`5a89f55c9e9d978cb089bb18b69a412d2b0ee788`；Session 006 實測補記 commit：`02bd13d24218e463eb015e870a4f553b139c2956`。
- 最新 PR #1 head：`02bd13d24218e463eb015e870a4f553b139c2956`，仍 Draft/Open、未合併，mergeable=false。該 head 的 CI run `47663394412`：tests job 已成功，security-master-live 仍執行中；Official Fundamental and Institutional Coverage run `47663394428`、Official Market Snapshot run `47663394411` 仍執行中，未宣稱整體成功。
- 尚未成功下載 CSV、尚未建立 parser／跨年度 fixtures、未寫入 Supabase、未合併 PR、未部署 Production。
- 下一步：查明 T89 日期區間查詢與 CSV 匯出請求格式；若其仍無法提供歷史資料，改由市場公告／官方公告逐筆建立可追溯事件來源，不以快照填補。


### Session 006 文件校正與最新驗收狀態

- 來源盤點文件已補正為實際探測結果，commit `2888f3fa88d4910ab7c530484c2438c44fcdf52d`；不再保留「尚未直接請求 API」的過時描述。
- T89 日期區間探測 workflow run `47663251153` 成功，artifact `15993910332`；該候選請求回傳 stat-only JSON，尚不可用。
- 最新 PR #1 head 為 `2888f3fa88d4910ab7c530484c2438c44fcdf52d`，PR 仍 Draft/Open、未合併，mergeable=false。
- 最新 head 的 CI run `47663487638`：tests job completed/success；security-master-live 尚在執行。Official Fundamental and Institutional Coverage run `47663487635`、Official Market Snapshot run `47663487610` 尚在執行，最終結果待回讀。
- 本 Session 僅完成官方來源探測工具及規格文件；CSV下載、parser、跨年度資料驗收仍未完成。


## 2026-12-06｜Session 007：雙中心同步啟動與外資資料整合契約

- Session：[Session 007](SESSION_LOGS/2026-12-06-session-007.md)。
- 依使用者 Q436 指示，同步核對研究中心及外資籌碼監測中心兩個 Repository、分支、PR 與 Actions。
- 研究中心：`develop/mvp-core`；PR #1 Open/Draft/未合併；當時最新 CI run `47663534001`、Official Market Snapshot run `47663533918`、Official Fundamental and Institutional Coverage run `47663533871` 均 success。Production 未部署。
- 外資中心：main head `edcb3d3dd2578fbece5f3d7a76f2b9dee5323b3c`；PR #8 Open/Draft；最新 Build and test run `47649133812` success。未修改外資中心。
- 查核外資中心 `market_daily_snapshots` schema、RLS 及 `lib/market.ts`，確認 payload 的 topBuys/topSells 各最多 100 檔，不是完整逐股法人全集；可用於市場廣度、產業彙總及候選股交叉驗證，不可將名單外個股當作 0。
- 新增 `docs/FOREIGN_FLOW_CENTER_INTEGRATION.md`，定義唯讀整合、schema version、日期與品質閘門、top-100 使用限制及後續測試順序；文件 commit `4467345bbe54d789aba97b9e21e9959172c7016d`。
- 新增 Session 007 紀錄 commit `0700d330237ec44d2919c981632977802ac22ce2`。
- 尚未執行外資中心 Supabase REST 真實查詢、尚未建立跨中心讀取器／fixture tests、未複製或匯入資料、未修改資料庫。
- 評分模型五構面／六構面仍待正式決策；本次未擅自變更權重。下一步先做逐市場法人資料真實欄位及總額一致性驗收，再建立跨中心 contract tests。
- PR #1 未合併、Production 未部署；所有雲端 migration 均未執行。


### Session 007｜外資中心版本欄位位置校正

- 再次比對外資中心 `lib/market.ts` 與 `app/api/cron/route.ts` 後確認：`snapshotSchemaVersion=10`、`scoreModelVersion` 位於合併日快照 `daily_snapshots.payload`；獨立市場表 `market_daily_snapshots.payload` 未內嵌版本欄位。
- 已修正 `docs/FOREIGN_FLOW_CENTER_INTEGRATION.md`，避免對不存在的欄位設計錯誤驗證條件；文件校正 commit `51c57e4df989d7bb79458aff9ca838ac1e0adcca`。
- Session 007 補充校正 commit `4a039c3d2a1467e3e34458d1b9fe78fd435c52fc`。


## 2026-12-06｜Session 008：Q437 評分架構決策核准

- Session：[Session 008](SESSION_LOGS/2026-12-06-session-008.md)。
- 使用者核准 DEC-004：保留六大研究分析模組（產業、法人籌碼、技術、量價、基本面、風險），第一版採五個計分項目（產業、基本面、法人籌碼、技術價量、估值與財務風險）。
- 技術＋量價、估值＋風險僅合併計分；各模組原始指標、訊號、解釋與排除旗標仍需分開保留。
- 暫沿用工程基準權重 20／25／20／20／15（合計 100）；未經回測，不視為正式投資權重。模型仍為 `0.1-provisional`。
- 更新 `docs/SCORING_MODEL_AUDIT.md` commit `626ec2baecec1233d6735bd8167c4db4bb62c8a9`；新增 `docs/DECISION_LOG.md` DEC-004 commit `aa0fdf5f66f958c2be3a61a5fcd35e37ed599027`；Session 008 commit `4093532cd594ce87adc57cbf31d7ebedf14988c5`。
- 本次未修改評分程式或測試；已查核現有 scoring.py，確認技術分數目前含均量比，risk 分項含 EPS／PE 及部分風險旗標。後續須先建立六模組資料字典，再拆分輸出層級；不自行創造新公式。
- 未合併 PR #1、未部署 Production、未執行 Supabase migration。


## 2026-12-06｜Session 009：依 v0.3 原定 S0–S6 盤點交付狀態

- Session：[Session 009](SESSION_LOGS/2026-12-06-session-009.md)。
- 使用者再次確認原定計畫優先；本次重新核對 v0.3 ODT、Session 008、GitHub 分支、PR、Actions 與實際程式／文件。
- 新增 `docs/DELIVERY_STAGE_STATUS.md`，逐項對照 S0–S6 原定交付、目前可查證成果、未驗收缺口及階段依賴。
- 結論：S0（三天 MVP）仍未整體驗收；S1 有當前主檔及分類字典基礎但缺歷史有效期間；S2 僅兩檔樣本歷史及已知公司行動驗證；S3–S5 有部分程式基礎但依賴資料尚未滿足；S6 尚未完成。
- 同一 HEAD 的 CI #47665723977、Official Market Snapshot #47665723990、Official Fundamental and Institutional Coverage #47665723981 均 completed/success；只代表 workflow 成功，不等於 S0 完成。
- PR #1 仍 Open／Draft、未合併；Production 未部署。本次未修改程式、未新增測試、未執行 Supabase migration。
- 下一步回到 S0，優先核驗官方法人／月營收逐市場覆蓋、至少5檔端到端追溯、資料排除測試及網站核心畫面；S0 未驗收前不宣告進入 S1。


## 12. DEC-005｜階段工作深度加倍原則（2026-12-07）

- 使用者已明確核准 DEC-005：各階段原定範圍及 S0–S6 順序不變，實際研究、開發、資料品質核對、異常測試及驗收證據原則上增加一倍。
- 每個工作包採「原定功能完成＋第二層獨立交叉驗證」；若工具、權限、外部來源或單次容量不足，拆成更多可驗收單位並揭露限制，不虛報完成。
- 新增 [S0 加倍深度執行清單](S0_EXECUTION_CHECKLIST.md)，包含官方行情、法人、月營收、5檔端到端追溯、異常排除、評分輸出、網站核心畫面及整體整合八個工作包。
- 本原則不授權新增原計畫外功能，不授權合併 PR 或部署 Production；重大操作仍依 DEC-002 取得使用者核准。


## 13. Session 010｜S0 加倍深度執行制度與驗收清單（2026-12-07）

- Session：[Session 010](SESSION_LOGS/2026-12-07-session-010.md)。
- 使用者核准 DEC-005：每階段實際研究、開發、測試與驗收深度原則上加倍；原計畫範圍與 S0–S6 順序不變。
- 新增 [S0_EXECUTION_CHECKLIST.md](S0_EXECUTION_CHECKLIST.md)，拆為 A–H 八個工作包，涵蓋官方行情、法人、月營收、5檔端到端追溯、異常排除、評分與候選輸出、網站核心畫面及整體交付稽核。
- 更新 DECISION_LOG、WORK_LOG、DELIVERY_STAGE_STATUS，將加倍深度規則納入正式紀錄。
- 文件 commits：checklist 274a60ee；DECISION_LOG ab3dd3c1；WORK_LOG 0db91f21；DELIVERY_STAGE_STATUS 0e236681。
- 文件提交後 CI run 47726186214、Official Market Snapshot run 47726186203、Official Fundamental and Institutional Coverage run 47726186215 當時仍執行中；未宣稱已成功。
- PR #1 仍 Open／Draft／未合併；Production 未部署；未執行 Supabase migration。


## 2026-12-07｜Session 013：第一版可操作介面

- 新增 `index.html`：股票搜尋、上市／上櫃篩選、排序、CSV 匯入、個股明細與明確標示的虛構示範資料。
- Vercel 專案已連結 repository；Preview deployment 已由 Vercel 回報 READY。
- Preview：https://tw-swing-stock-research-9kgrt2acr-tw-foreign-flow-center.vercel.app
- Session Log：[2026-12-07-session-013.md](SESSION_LOGS/2026-12-07-session-013.md)
- 限制：尚未接正式行情 API、尚未跨瀏覽器人工驗收；非 Production，正式 100 分模型尚未開放。


## 2026-12-07｜Session 014：上市上櫃真實行情接入與主檔過濾驗證

- Session：[Session 014](SESSION_LOGS/2026-12-07-session-014.md)。
- 新增 Vercel API `api/market.js`，同時接入 TWSE／TPEx 官方最新行情及官方股票主檔；行情代號須與同市場股票主檔配對，才進入普通股清單。
- 真實 API 驗證 HTTP 200、status=ok、資料日 2026-12-04；最終普通股範圍依既有證券種類規則排除 TDR 後：TWSE 普通股主檔 1,088、行情配對 1,087、有效 1,080；TPEx 普通股主檔 900、行情配對 898、有效 865。合計有效普通股 1,945 檔。
- 已核對代表性個股：2330 台積電（上市）及 3105 穩懋（上櫃）均成功配對，價格、成交股數及成交金額欄位有值。
- UI Preview 已部署 READY，頁面 HTTP 200，含官方行情更新、股票主檔配對數及排除數顯示。
- 除錯過程曾發生 API HTTP 500，已定位並修正錯誤換行字元；修正後重新部署，API HTTP 200。另修正完整／部分來源狀態標示。
- Preview UI：`https://tw-swing-stock-research-lyap1av6j-tw-foreign-flow-center.vercel.app`；API 驗證 deployment：`dpl_48o8CCRyWqjkVUNwu7EEUhZX83Y4`；UI deployment：`dpl_8yF8JNdrDh5eUrRPsa9BK8o9ZPMT`。
- 尚未完成第二層全市場覆蓋率／重複代號核驗、異常情境自動化測試及瀏覽器人工驗收；不宣稱 S0 已驗收。
- PR 未合併、Production 未部署、Supabase migration 未執行。正式 100 分模型及候選排名尚未啟用。

- 最終普通股範圍校正：排除 TDR 代碼後，API 再次驗證 HTTP 200、資料日 2026-12-04、1,945 檔普通股（上市 1,080、上櫃 865）；最終頁面 HTTP 200。初版 1,954 檔曾包含部分 TDR，已以最終數字取代。

- 第二層一致性抽查：TWSE 1,080 筆、TPEx 865 筆均無重複代號、日期不一致、核心欄位缺漏或 OHLC 邏輯錯誤；此為單日快照抽查，非全歷史覆蓋率認證。

- 使用者驗收發現清單仍為 0；檢查上傳畫面確認使用舊 Preview URL，並發現頁面缺少自動執行 `loadOfficial()`。已修正並部署新 Preview（commit `e683d9e`，READY）；新頁 HTTP 200，API HTTP 200/status=ok，1,945 筆行情，API 中可查得 2330、3105。真實瀏覽器互動驗收仍待完成。詳見 Session 014 第 7 節。


## 2026-12-07｜Session 015：第一版評分架構資料就緒度介面

- Session：[Session 015](SESSION_LOGS/2026-12-07-session-015.md)。
- 依使用者確認進入下一階段，於操作台新增五個計分項目、暫定權重與資料就緒度表；技術價量只標示部分資料，其餘必要資料尚待接通。
- 明確揭露單日行情不足以計算 MA20／MA60、RSI、MACD、20日量比及正式 100 分總分；不產生假分數、不啟用正式排名。
- 程式 commit：`2413001108a15c0734f27bc777e5069711e1a546`；Preview deployment `dpl_UZ1QbS4NXPreL7XcbdyEQiQYSjwL`，狀態 READY。
- 該 commit 的 Vercel check 查詢時仍為 pending；未取得完整 CI 成功證據。未合併 PR、未部署 Production、未執行資料庫 migration。
- 下一步：法人與月營收來源真實欄位驗證，並接入至少 60 日有效歷史行情；S0 尚未驗收，正式評分仍關閉。


## 2026-12-07｜Session 016：三大法人資料來源接入第一版

- Session：[Session 016](SESSION_LOGS/2026-12-07-session-016.md)。
- 新增 `api/institutional.js`，建立 TWSE T86 與 TPEx 逐股法人資料第一版 adapter；上市外資欄位指定為「不含外資自營商」淨買賣超，另保留投信、自營商及三大法人合計。
- 個股明細新增法人籌碼顯示區，依個股行情日期讀取官方資料；找不到資料時顯示缺值，不視為零。
- Preview deployment `dpl_EuTHgrtNMFn4oMs4xUgspsgGqvYM` 已 READY；URL：https://tw-swing-stock-research-o5d17d5vf-tw-foreign-flow-center.vercel.app/
- 程式 commits：`ac198151`、`acc2d3f2`、`6bc0fc2b`、`aa040acc`。
- 重要限制：尚未取得 Preview API 的真實 HTTP JSON 回應，故不能宣稱法人資料已成功接通或通過欄位驗收；TPEx payload、兩市場筆數、2330/3105 數值及第二層異常測試待完成。
- 未修改正式評分公式，未啟用正式排名，未合併 PR、未部署 Production、未執行 Supabase migration。


## 2026-12-07｜Session 017：法人資料解析修正與技術指標初步接入

- Session：[Session 017](SESSION_LOGS/2026-12-07-session-017.md)。
- 修正法人 parser：TWSE／TPEx 依官方普通股主檔過濾；TPEx 重複欄名改用 24 欄位置解析及兩層會計恆等式驗證。2026-12-04 實測 API HTTP 200、TWSE 1,065、TPEx 768、總計 1,833；2330、3105 均有真實資料，錯誤合計筆數 0。2026-12-03 再測亦成功。
- 新增 `api/history.js`：TWSE STOCK_DAY 與 TPEx afterTrading/tradingStock；2330、3105 均回傳 64 個交易日（2026-09-01 至 2026-12-04），HTTP 200、無月度錯誤。
- UI 加入 MA20、MA60、RSI14、MACD DIF/Signal/Histogram、VR20 初步計算。數值及未還原價格限制詳 Session 017。
- 最新 Preview：`dpl_7rZYek6vPrgmcxSHXHu8soVn42To` READY；https://tw-swing-stock-research-rk9ya789t-tw-foreign-flow-center.vercel.app/
- 程式 commits：`1991d838`（法人 parser 修正）、`3e832da8`（歷史行情 API）、`e254906c`（技術指標 UI）。
- 未做瀏覽器 E2E；技術指標尚未整合還原價；法人多日累積、營收／財務／估值／產業仍待完成。正式評分未啟用；未合併 PR、未部署 Production、未執行 DB migration。


## 2026-12-07｜Session 018：法人 5／20 日累積與公司行動調整價第一版

- Session：[Session 018](SESSION_LOGS/2026-12-07-session-018.md)。
- 新增 `api/institutional-history.js`，直接讀取 TWSE T86／TPEx dailyTrade 官方逐日資料，計算 Inst5／Inst20 外資、投信、自營商及三大法人合計；缺少任何個股觀測值即標示 insufficient_coverage，不補零。
- 真實測試：2330、3105 均取得最近 20 個交易日，Inst5／Inst20 四類累積完整。數值與歷史錯誤細節見 Session 018。
- 新增 `api/corporate-actions.js`，讀取兩交易所除權息、減資、面額變更官方結果端點；`api/history.js` 保留 raw_close 並可依傳入官方事件計算 adjusted_close。UI 已顯示法人累積及公司行動調整狀態。
- 公司行動限制：2330 查得 1 筆 TWSE 官方事件並套用 factor，但事件完整性未認證；3105 的 TPEx 減資／面額端點仍欄位不符，故 adjusted price 不認證。不可將樣本事件結果視為完整還原價。
- 首次內部 API self-fetch 曾回 401，已改為前端直接呼叫官方事件 API 再傳事件資料；Inst history 也改為直接讀官方來源。最終 smoke test 及最新部署 READY 狀態仍待查。
- 程式 commits：`6d53750d`、`a61babf4`、`693e515c`、`93b7bc97`、`63e0c66e`、`84ebeb60`、`a987e553`、`850d32ae`、`9eaf4ca5`、`c90fbb9a`。
- 最新 Preview deployment：`dpl_AbUx8vA83X79NmJiQicVzcmKeakt`；https://tw-swing-stock-research-ioo0lkvqq-tw-foreign-flow-center.vercel.app/ 。
- 未啟用正式評分；未合併 PR、未部署 Production、未執行 Supabase migration。


## 2026-12-07｜Session 019：TPEx 公司行動解析強化與法人每日快照保存

- Session：[Session 019](SESSION_LOGS/2026-12-07-session-019.md)。
- TPEx parser 修正：官方回應有多個 table 時優先選擇非空資料表；欄位名稱比對加入空白及全形括號正規化。Commit：c6e9fe35ce693fdaf5bf463fee35fa27be44032c。Preview READY，但 3105 的三類事件端點尚未完成真實 payload 及逐筆核對，調整價仍不認證。
- 法人快照保存：確認獨立 Supabase Project tw-swing-stock-research（ACTIVE_HEALTHY）已有 private/RLS institutional_flows 表，不需 migration。新增 scripts/capture_institutional_snapshot.py，直接擷取 TWSE T86／TPEx dailyTrade、過濾官方普通股主檔、檢查法人合計恆等式、保留原始 payload 與 SHA-256，並將不同 captured_at 的快照 append-only 保存。
- 新增 .github/workflows/daily-institutional-snapshot.yml，預定週一至週五台灣時間 16:15 執行；目前尚未合併至 default branch，因此 schedule 尚未啟動。尚未取得實際 Actions 執行紀錄，Supabase institutional_flows 仍為 0 rows；不得宣稱已完成真實資料上雲。
- Writer 與 workflow commits：aaa0591a、e6a4f198、115c56ae、542ed268、9c82e71。Session 文件 commit：fc1daa8b。
- 最新 Preview：deployment dpl_3PEbxV3dVCmtDKyMckqcbW3LBiGU，READY；https://tw-swing-stock-research-h9xznew24-tw-foreign-flow-center.vercel.app/
- 未新增 migration、未啟用付費服務、未合併 PR、未部署 Production。下一步需取得 TPEx 真實 payload 完成 parser 驗收，並實際執行一次法人快照 workflow 驗證寫入與重複執行行為。


## 2026-12-07｜Session 020：法人快照實際上雲與 TPEx 3105 公司行動稽核

- Session：[Session 020](SESSION_LOGS/2026-12-07-session-020.md)。
- 法人快照 workflow run [47755213255](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47755213255) 成功；資料日 2026-12-04，TWSE 1,068 檔、TPEx 768 檔，合計 1,836 筆。兩市場均完成 Supabase 寫入與 succeeded ingestion-run markers。
- Supabase 交叉驗證：成功快照筆數與 marker 相符；唯一代碼數等於筆數；法人合計恆等式錯誤 0；SHA-256 長度異常 0。available_at 維持 NULL，未將擷取時間冒充公告可得時間。
- 曾有三次錯誤市場枚舉造成的部分寫入（各 800 筆 TWSE），以及一次完整資料寫入但 marker 欄位缺漏的批次；均已在 data_ingestion_runs 標記 failed，並排除於研究讀取。修正市場值為 TPEx，補上 pipeline_name/source_name。
- TPEx 3105 官方公司行動稽核 workflow run [47754955142](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47754955142) 成功；876 筆、44 個月歷史中查得 3 筆除息事件，前一交易日收盤價逐筆差異 0.00 元；減資及面額變更結果中未查得 3105 事件。完整摘要：[3105 公司行動稽核](audits/2026-12-07-tpex-3105-corporate-action-audit.md)。Artifact ID 16031723478，SHA-256 bb8a1f399e730541e830c51ff735e04710c540351ed31bece86a8ab393c6cfce。
- Parser 修正：TPEx revivt、pvChgRslt 選取非空結果表格；新增兩項回歸測試。CI 單元測試成功；live TPEx security-master smoke 在另一個 CI run 因官方端點 HTTP 520 失敗，列為外部來源連線風險，不宣稱整體 CI 全綠。
- Preview READY：https://tw-swing-stock-research-d4vy2cgq1-tw-foreign-flow-center.vercel.app/。未合併 PR、未部署 Production。每日 schedule 尚未在 default branch 啟動。


## 2026-12-07｜Session 021：法人快照讀取閘門、Inst5／Inst20 資料庫計算與整合驗證

- Session：[Session 021](SESSION_LOGS/2026-12-07-session-021.md)。
- 程式 commit：`30bfbe23`（Supabase verified views reader）、`41bf2ca2`（分頁與歷史回補程式）、`028dc50e`（修正回補 workflow expression）、`f1c90a43`（migration 檔名對齊 Supabase 實際版本）。
- 新增 Supabase views：`v_verified_institutional_flows`、`v_verified_institutional_snapshot_dates`。僅讀取 succeeded、error_count=0、validation=passed，且 market/date/captured_at 精確配對的完整快照；raw_payload 與 SHA-256 不公開。
- Vercel Preview branch-scoped env 僅設定 Supabase URL 與 publishable key；未設定 Production env，未使用 service-role key。兩個法人 API 改讀 Supabase verified views。
- 每日法人 API 實測 HTTP 200：TWSE 1,068 檔、TPEx 768 檔，合計 1,836。修正 PostgREST 1,000 列預設上限，加入 Range pagination。
- 首次回補 workflow run [47757178603](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47757178603) 因 workflow input expression 誤加跳脫字元，腳本收到 `\\20` 並在資料擷取前退出，未寫入該次回補資料；修正後的回補 workflow run [47757237661](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47757237661) 成功；TWSE／TPEx 各 20 個完整交易日（2026-11-06 至 2026-12-04）。TPEx 15,656 列、TWSE 21,603 列；兩市場 matched_rows=rows_inserted=unique_symbols，法人算術錯誤 0、SHA-256 異常 0、incomplete snapshots 0、available_at 非 NULL 0。
- 2330、3105 Inst5／Inst20 API 均回 HTTP 200、20 日完整；四項 Inst20 數值均經獨立 Supabase SQL 重算一致。缺少個股資料仍回 insufficient_coverage/null，不補零。
- 新增 Node.js 測試並納入 CI；CI run [47757969610](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47757969610) completed/success。文件紀錄提交後 CI run [47758571678](https://github.com/MikeChou/tw-swing-stock-research/actions/runs/47758571678) 首次 live security-master smoke 遇 TPEx TLS connection reset，tests job 成功；僅重跑失敗的 live job 後 attempt 2 completed/success。
- Supabase migrations 實際版本：20261207053000、20261207053014、20261207053117；GitHub migration filenames 已與實際版本對齊。
- 最新 Preview READY：[dpl_2XZ1T9MhtVkgQK3qHsQZeZF4Bvn5](https://vercel.com/tw-foreign-flow-center/tw-swing-stock-research/2XZ1T9MhtVkgQK3qHsQZeZF4Bvn5)；https://tw-swing-stock-research-a9eucs52f-tw-foreign-flow-center.vercel.app/
- 未合併 PR、未部署 Production；正式評分權重及進出場規則未變更。20 日回補不代表已完成全歷史資料或 S6 回測資料。
- Inst5／Inst20 目前由 Supabase 日快照即時計算並使用 Vercel 5 分鐘 response cache；尚未建立獨立物化 aggregate table。每日正式 snapshot schedule 尚未在 default branch 啟動。


## 2026-12-07｜Session 022：Preview 個股明細異常診斷與技術指標缺值修正

- Session：[Session 022](SESSION_LOGS/2026-12-07-session-022.md)。
- 核對最新 Preview deployment `dpl_7s2CMuXZiXK6thJfj5eJktJy6n16`，其 commit 為 `b28f0f9410d1cd888ff022a8359c09f82c04f81d`，狀態 READY。
- 確認技術指標根因：`Number(null) === 0` 使缺失的 adjusted_close 被誤判為有效值，可能將整段價格序列變成 0。修正為必須完整、非空、有限且正數，否則使用 raw close；不代表公司行動調整價已認證。
- 修正 commit：`4ab51e5604c1b3701ad09129edd08f1752e79e89`；新增 guard 測試 commit：`0dca78c7a76c6412c4a62d23e11b8a87810d42ef`；Session 文件 commit：`5f341dcc6131f7f3b61aa6380ab7b668d8bed1d8`。
- 隔離 Node 測試 2/2 通過；完整 CI 及修正分支 Preview 尚待回讀。
- Supabase SQL 重算 3105 最近 20 日：外資 +4,227,646、投信 +19,274,735、自營商 -915,298、合計 +22,587,083 股，與 Session 021 基準一致。2330 最近 20 日亦與 Session 021 基準一致；2026-12-04 日資料存在。
- 3105 Inst20 截圖差異及 2330 載入中尚未取得 live API JSON／瀏覽器網路證據，根因未確認；Vercel Runtime Logs 回 403，執行環境無法解析 Preview 網域 DNS。不得將快取假說或截圖載入狀態當成已確認根因。
- 本次未修改法人聚合、Supabase schema／資料、正式評分規則；未合併、未部署 Production。

- Draft PR #3 已建立，目標為 `feature/first-usable-dashboard`；修正分支 Preview `dpl_Hq8uqbVuEVdbiDVUmzgcf1tKhPkZ` READY。Vercel build/deployment completed，但瀏覽器與 API 驗收仍待完成。CI 因目前 workflow 未涵蓋 `fix/**` push、PR 只觸發 main，尚未自動執行；隔離 Node 測試 2/2 通過。


## 2026-12-07｜Session 023：修正分支 Preview 環境設定補齊與 CI 觸發修正

- Session：[Session 023](SESSION_LOGS/2026-12-07-session-023.md)。
- 查明法人 API 失敗的直接設定缺口：Vercel 的 `SUPABASE_URL` 與 `SUPABASE_PUBLISHABLE_KEY` 僅綁定 `feature/first-usable-dashboard` Preview，未綁定修正分支 `fix/preview-detail-indicator-null-guard`。
- 已將相同兩項設定新增為修正分支專屬 Preview env；未設定 Production，未使用 service-role key。
- 新增 Preview deployment `dpl_9S7v9zcpmQ8hAuL5bxEzHyxjoFZn`（READY，commit `1c1e34f0b816d05d11678d761dadbb9cd22d7a71`）；再以 CI workflow 更新 commit `ab2344a21cc0393dc73a0706c356dda5d4ce4c63` 建立最新 Preview `dpl_AyYUjGWZJXX4qneHEpfLvqYuJqLc`，最終狀態待回讀。
- 修正 CI 觸發：push 增加 `fix/**`；pull_request 增加 base `feature/first-usable-dashboard`。截至 Session 023，尚未取得對應 GitHub Actions run，未宣稱完整 CI 通過。
- C549 三項問題：3105 技術指標 null guard 已提交且隔離 Node 測試 2/2 通過；3105 Inst20 與 2330 法人載入的 SQL 基準已確認，但 live API JSON 與瀏覽器 E2E 仍待驗收。
- PR #3 維持 Draft／Open；未合併 main、未部署 Production、未修改 Supabase schema／資料、未修改正式評分權重或交易規則。


## 2026-12-07｜Session 024：Preview API 與使用者截圖驗收

- Session：[Session 024](SESSION_LOGS/2026-12-07-session-024.md)。
- 2330 台積電：Preview API HTTP 200；Inst5 5/5、Inst20 20/20，missing_stock_dates=[]、errors=[]；日法人與 Inst5／Inst20 三項加總均正確。Inst20 外資 -158,355,228、投信 +25,605,974、自營商 +36,470,286、合計 -96,278,968 股，為完整 20 日結果，不能僅因數值大判定錯誤。
- 3105 穩懋：Preview API HTTP 200；Inst5／Inst20 完整，數值與 SQL 基準及使用者截圖一致。技術指標截圖顯示 MA20 491.00、MA60 504.55、RSI14 54.45、MACD DIF 15.068、Signal 0.443、Histogram 14.625、VR20 73.4%。
- C549 三項問題由截圖及 API 證據通過；2330 技術指標畫面未出現在截圖中，仍待驗收。
- PR head `ed650d1c90d93d619c26099ec44955ec3a51f658` 的 GitHub Actions push run #637（ID `47770146742`）與 pull_request run #638（ID `47770153305`）均 completed／success；tests 與 security-master-live jobs 全部 success。
- S0 整體仍未通過：五因子評分、候選排序、理由、觀察價、進場條件、風險控制及部位指引尚未完整交付。
- PR #3 維持 Draft／Open；未合併、未部署 Production。



## 2026-12-07｜Session 026：S0 資料組裝與 C549 回歸驗收

- Session：[Session 026](SESSION_LOGS/2026-12-07-session-026.md)。
- PR #6：https://github.com/MikeChou/tw-swing-stock-research/pull/6，Draft／Open；head `b480fb4895976663712364c568d0cab70a52689c`。程式 head `b480fb4895976663712364c568d0cab70a52689c` 的 PR CI run #684（ID `47779743604`）全部 jobs completed／success：Python、Node、官方 TWSE／TPEx security-master live smoke 與 snapshot artifact upload 均通過；後續文件更新 commit 的新 run 仍執行中。
- C549：3105 Preview 65 日技術指標獨立重算與原截圖吻合；2330 Preview 65 日技術指標 API／獨立計算已完成，畫面仍待使用者確認；法人問題沿用 Session 024 API／畫面通過證據。
- 新增嚴格 S0 資料組裝與前端歷史資料完整性閘門；缺資料／未認證／未來可得資料不進評分，不補零。
- Supabase 只讀盤點：stock_master 2 檔且未分類；daily_prices 兩檔各 876 筆；institutional_flows 兩檔各 24 筆但 available_at 全為 NULL；monthly_revenue 0 筆；adjusted_daily_prices 0 筆。故五檔真實端到端正式評分尚不可行，需先補可信資料。
- v0.3 Rev3M 定義為最近 3 個已公告月份年增率方向與變化，未提供唯一數值公式；本次不自行發明。
- 未合併、未部署 Production、未改 schema／資料或權重。


## 2026-12-07｜Session 027：2330 技術指標畫面驗收

- 使用者提供 2330 Preview 截圖，65 個交易日；MA20 2217.50、MA60 2357.04、RSI14 48.21、MACD DIF -23.530、Signal -37.185、Histogram 13.655、VR20 73.6%。七項均成功顯示，C549 的 UI 呈現項目通過。
- 與 Session 026 獨立重算相比，MA60、MACD DIF／Signal／Histogram 有小幅差異；MA20、RSI14、VR20 一致。尚未查明原因，須以同一 65 日 API payload、同一價格欄位與函式版本重現，不可直接歸因捨入或改公式迎合畫面。
- 因此 UI 呈現驗收通過；數值一致性仍待追查。未改公式／資料庫／權重，未合併或 Production 部署。
- Session：[027](SESSION_LOGS/2026-12-07-session-027.md)。


## 2026-12-07｜Session 028：2330 數值根因與歷史日期前視偏誤修正

- 以同一 Preview API 65 日資料重算，原始 close 得 MA60 2357.75／MACD DIF -23.679／Signal -37.402／Histogram 13.723；套用官方 2026-09-16 除息參考價 factor 0.9970607966457022 後，MA60 2357.04／DIF -23.530／Signal -37.185／Histogram 13.655，七項與使用者截圖全部吻合。先前差異是使用不同價格序列，不是公式錯誤。
- 發現 `/api/history?to=2026-12-04` 回傳 2026-12-07、65 日，因 API 只用 end date 選月份，未過濾 end date 之後交易日，造成前視偏誤。
- 已修正 API end-date filter；前端 historyReady/loadTechnical 嚴格要求最後交易日等於股票摘要 trade_date；新增 API 日期邊界測試及 requested date mismatch 測試。
- 公司行動 UI 狀態改為分別呈現事件資料載入狀態與 coverage certification，避免把 status=ok 誤讀為覆蓋已認證。
- GitHub Actions run #47782304628（head `0851811f76ee10365bc364c59dc956291f30943a`）全部通過：Python、Node、TWSE／TPEx live smoke、snapshot artifact upload。
- Vercel Preview deployment 被每日 100 次 API deployment quota 阻擋（402）；不改付費方案、不部署 Production。舊 Preview commit 不含本次修正，待限額恢復再做真實 Preview 驗收。
- Session：[028](SESSION_LOGS/2026-12-07-session-028.md)。PR #6 維持 Draft／Open，未合併。


## 2026-12-07｜Session 029：S0 整合分支與重複資料防護

- Session：[Session 029](SESSION_LOGS/2026-12-07-session-029.md)。
- PR #6 是 PR #3 的後續分支，且已包含 PR #5 的 research output 程式與測試；已建立統一分支 `feature/s0-integrated-delivery`，從 PR #6 head 延伸，對 base `feature/first-usable-dashboard` ahead 48、behind 0。
- 資料組裝新增價格交易日、法人交易日、產業快照重複檢查；新增三項測試，避免重複來源紀錄被 dict 靜默覆蓋。
- 最新 CI run #47790967375 queued；尚待回讀，不宣稱通過。
- 未合併 main、未部署 Production、未修改 Supabase schema／資料、權重或策略規則。


## 2026-12-07｜Session 030：PR #7 建立與三層紀錄核對

- Session：[Session 030](SESSION_LOGS/2026-12-07-session-030.md)。
- 已建立統一 S0 Draft PR #7：`feature/s0-integrated-delivery` → `feature/first-usable-dashboard`；PR head `50264d85f292b29b5123ae5760137f4f9a02b316`，18 files changed，894 additions／8 deletions；GitHub 回報 mergeable=true，仍為 Draft／Open，未合併。
- PR #7 整合 PR #3、#5、#6 已有程式；PR #3/#5/#6 均保留，不擅自關閉。
- 最新 head 對應 Actions runs #47791082529、#47791055489 均 completed／success；run #47790967375（程式 commit）亦 completed／success。CI 通過不等於 Preview／真實五檔／S0 驗收通過。
- 三層紀錄檢查：WORK_LOG 已索引 Session 029；DECISION_LOG 現有 DEC-001 至 DEC-005，未產生新的重大產品／架構決策，本次不新增決策編號；新增本 Session 作為本輪最新紀錄。
- 未合併 main、未部署 Production、未更動 Supabase schema／資料、未修改 v0.3 權重及策略規則。
- 下一步：進入三項產品交付工作：評分引擎與組裝器串接、首頁候選排名、個股研究摘要頁；真實股票資料缺口依 v0.3 排除規則處理，不再擴大成獨立資料研究工程。


## 2026-12-07｜Session 031：S0 評分流程、API 與研究介面第一輪串接

- Session：[Session 031](SESSION_LOGS/2026-12-07-session-031.md)。
- 本輪完成三項核心交付：
  1. 新增 `src/tw_swing/research_pipeline.py`，將 point-in-time `data_assembler` 與 `build_research_watchlist` 串接，保留來源排除、評分排除、逐市場統計及來源 provenance。
  2. 新增 `api/research.py` serverless adapter：POST 接受標準化來源資料後呼叫 S0 pipeline；限制 2MB request body；缺少欄位／型態錯誤拒絕；GET 明確回覆 source adapter 尚未設定，不假裝已有資料庫即時候選。
  3. `index.html` 新增獨立 S0 研究候選排名表及個股研究摘要區，呈現五構面、理由、觀察條件、風險與部位提示；只接受 API 真實評分輸出，不以單日行情／示範資料製造分數。
- 新增 `tests/test_research_pipeline.py` 三項端到端邏輯測試（五檔上市上櫃混合、壞資料排除不阻擋好股票、limit 不影響合格總數）；新增 `tests/test_research_api_adapter.py` 驗證 API adapter 可匯入及 body size guard。
- CI 初次測試發現測試 fixture 型態錯誤及浮點精度斷言錯誤，均已修正；最新程式／測試 head `c0a3cf6182117787cf6be42a114716d846caeb78` 的 Actions runs #47793854835（tests + live security master）及 #47793844932 尚在執行／排隊，未宣稱通過。
- **重要未完成項目**：目前 API 只接受已標準化 POST payload；GET 的 Supabase source adapter 尚未設定。現有 Supabase schema／資料仍不足以支援真實五檔完整評分。UI 已清楚顯示此狀態；不可將五檔合成測試視為真實股票驗收。
- PR #7 維持 Draft／Open；不合併 main、不部署 Production、不改 Supabase schema／資料、不改 v0.3 權重或規則。
- 下一步：確認最新 CI；檢查 Vercel Python function 部署相容性與 Preview 限額；建立 Supabase normalized source reader（先讀 schema／現有 view，不自行假設 table 欄位）；串接 GET 後以真實股票驗證，並完成首頁及研究摘要畫面 Preview 驗收。


## 2026-12-07｜Session 032：首頁研究摘要語法回歸修正與 CI 驗證

- Session：[Session 032](SESSION_LOGS/2026-12-07-session-032.md)。
- 在新增首頁 inline-script syntax test 後，CI 先後捕捉到研究摘要 renderer 的 HTML 字串引號錯誤；已修正 `index.html` 的 `showResearchDetail` 字串拼接，並保留語法測試。
- 最新程式 HEAD：`4d98de52191783612cfed7d3fc3a5dfa9df10239`。
- 最新 Actions run #47794403864：tests job completed／success（包含 189 項 Python tests、Node tests 及首頁 inline JavaScript syntax test）；security-master-live job 在紀錄時仍執行中，尚未宣稱整體 workflow success。
- 新增交付仍為：pipeline assembly→scoring、POST API adapter、首頁候選排名及個股研究摘要 UI。正式 Supabase GET source reader 尚未接通；五檔真實股票驗收未完成。
- PR #7 維持 Draft／Open；未合併 main、未部署 Production、未修改 Supabase schema／資料、v0.3 權重或策略規則。


## 2026-12-07｜Session 033：Supabase 真實來源盤點、C549 回歸保留與資料就緒探針

- Session：[Session 033](SESSION_LOGS/2026-12-07-session-033.md)。
- 重新盤點實際 Supabase 專案 `jtubwbybyzyiyohromgc`，確認資料表筆數：stock_master 2、daily_prices 1,752、institutional_flows 47,008、monthly_revenue 0、adjusted_daily_prices 0、corporate_action_events 0；目前沒有 valuation_snapshots、industry_strength_snapshots 資料表。
- TWSE 2330 與 TPEx 3105 的 daily_prices 各 876 筆，日期 2023-05-02 至 2026-12-04；stock_master 僅各 1 檔，instrument_type 均為 unclassified。
- 2330、3105 各有 24 筆法人資料（2026-11-06 至 2026-12-04），但 available_at 24/24 均為 NULL。不得用 captured_at 代替 available_at，否則破壞 point-in-time 防前視原則。
- Vercel 環境變數盤點：Supabase URL／Publishable Key 目前只設定於 `fix/preview-detail-indicator-null-guard` 與 `feature/first-usable-dashboard` 的 Preview branch scope；`feature/s0-integrated-delivery` 沒有對應設定。未複製、修改或揭露 secret，未改動其他分支設定。
- 新增 `src/tw_swing/supabase_reader.py`：只讀檢查必要來源表筆數；缺表、空表、不可讀筆數均回報 blocker，不產生分數、不補零。
- 更新 `api/research.py` GET：回傳即時來源就緒狀態；缺少 Preview env 時明確回報 `source_configuration_missing`；來源缺漏時回報 503 並保持 `scoring_enabled=false`。
- 新增 `tests/test_supabase_reader.py`，測試未設定 URL／Publishable Key 時 fail-closed。
- C549 回歸：本分支已保留 `api/history.js` 的 `trade_date <= requested end date` 截斷，以及 `historyReady()` 日期一致性閘門；`tests-js/history-window.test.js` 驗證 2026-12-04 請求不回傳 12/07；`tests-js/history-quality.test.js` 驗證技術指標拒絕日期不一致／partial／錯誤／重複／不足 60 日資料。公司行動調整後 2330 MA60/MACD 與使用者截圖一致的 C549 數值校正沿用 PR #6 文件證據，未改動計算公式。
- 最新程式 HEAD `dc47029925cf14b6e3d037ff1235662dc17668d3`；Actions run #47795288202：tests job success、security-master-live job success、整體 completed/success。
- 尚未完成：本分支 Preview env 缺失；月營收、估值、產業資料缺漏；法人 available_at 缺值；證券主檔尚未分類。故仍無法產生真實 S0 排名。沒有執行 schema migration、資料回填、PR merge 或 Production deployment。


## 2026-12-07｜Session 034：可操作個股研究摘要與透明分項評分

- Session：[Session 034](SESSION_LOGS/2026-12-07-session-034.md)。
- 唯一交付目標：輸入股票代號／名稱，選取上市或上櫃股票，查看個股研究摘要與可驗證的初步分項評分。
- 已將既有 Preview branch 的 Supabase URL／Publishable Key 以不輸出明文的方式複製至 `feature/s0-integrated-delivery` Preview scope；未設定 Production、未揭露 secret。
- `index.html` 新增技術價量（20）與法人籌碼（20）分項評分顯示，沿用既有 provisional scorer 規則；只有技術資料完整、Inst5 5/5 與 Inst20 20/20 均完整時才計分。兩項皆完整才顯示 X/40；其餘 60 分明確標示未計算，不補零、不顯示 100 分總分。
- 加入 `tests-js/partial-score.test.js`；C549 價格序列安全閘門加強：僅在 `event_history_completeness=certified` 時採用 adjusted_close，未認證時使用原始收盤價，保留歷史 end-date filter 與日期品質檢查。
- Preview 部署 `d5f51a50b61c12fa3721d6687d7310dfe9dcbf18` READY；行情、法人、法人歷史、歷史行情 API 均完成 HTTP 實測。2330（2026-12-04）歷史 64 筆；Inst5 5/5、Inst20 20/20；初步分項為技術 13/20、法人 8/20、小計 21/40。此為分項結果，不是完整 100 分模型。
- `/api/research` 回應 503／source_incomplete；完整 S0 排名尚未啟用，符合目前真實資料缺漏的 fail-closed 規則。
- Actions run #783 success。run #787 因舊測試輔助程式未傳入新增的事件覆蓋參數而失敗；已於 `a55353303d8293c90429440227b821a2aefc3a1b` 修正測試並新增未認證公司行動不得使用還原價測試，run #791 當時仍 in_progress，待回讀。
- Vercel 建立新部署遭 HTTP 402（每日 API deployment 免費額度已超限，需 24 小時後重試），故 Preview 仍是早於最後安全閘門修正的部署；不可宣稱最新程式已完成 Preview 驗收。
- PR #7 維持 Draft／Open；未合併 main、未部署 Production、未修改 Supabase schema／資料、未改 v0.3 權重或策略規則。

## 2026-12-07｜Session 035：修正 VR20 單位錯配與官方資料連線韌性

- Session：[Session 035](SESSION_LOGS/2026-12-07-session-035.md)。
- 修正個股摘要的 VR20 部分評分單位：指標本身以百分比輸出（100 = 1 倍），原評分卻用 1.2–3.0 比較；現改為 120–300，保留既有 1.2–3.0 倍條件與 +2 分，不改權重或策略。
- 新增 VR20 120／300 邊界及 119.9／300.1 外側測試。
- PR CI run #802（47799060203）之 Python／Node tests 成功；security-master-live 因 TPEx 官方端點 HTTP 525 暫時性 SSL handshake 錯誤失敗。已讀取 job log 確認不是 parser 欄位錯誤。
- collector.fetch_json 加入有限重試：僅對暫時性 HTTP／網路／逾時錯誤重試，永久 4xx 不重試；新增對應單元測試。
- 程式提交：9837ab3、81b40e5、aa257b0、8fba385；Session 文件提交 b4ae8c4。最新程式 HEAD：8fba385592108fa9005c0fc62216153e88a13256；Session 文件後續 commit：b4ae8c44ad138417aff77b32c64a90791d9b5742。
- 最新修正的 Actions 尚待回讀；不得宣稱 CI 已通過。Vercel Preview 最新版本仍未部署驗收；PR #7 維持 Draft／Open，未合併 main、未部署 Production、未修改 Supabase schema／資料。


## 2026-12-07｜Session 036：修復部分評分測試、最新 Preview 實測與 Supabase 讀取阻塞定位

- Session：[Session 036](SESSION_LOGS/2026-12-07-session-036.md)。
- 修正 `tests-js/partial-score.test.js` 的函式擷取器；最新 commit `51aaf92ca60b34f6cd204cc55f81ac572382cb99` 的 Actions run #815（push）與 #816（pull_request）均 completed／success。
- 最新 Preview `dpl_2wyKvg3gXUsCkFpCTzeXcJuxhDWR` READY，commit `51aaf92`。首頁 HTTP 200；行情、法人與歷史 API 實測均 HTTP 200；2330 歷史 64 筆、截至 2026-12-04；法人資料 1,836 筆。
- 市場日期仍需分開處理：TWSE 行情資料日 2026-12-04（1,080 檔），TPEX 行情資料日 2026-12-07（858 檔），不得把兩市場資料錯配成同一交易日。
- `/api/research` 仍 HTTP 503／source_incomplete。唯讀 Supabase SQL 查得 stock_master 2、daily_prices 1,752、institutional_flows 47,008、monthly_revenue 0；上述前四表均啟用 RLS 但沒有 SELECT policy，故 Preview 使用 Publishable Key 的探針看不到資料列，錯回 0。這是權限可見性問題，不是表內資料不存在。
- valuation_snapshots、industry_strength_snapshots 仍缺表，monthly_revenue 為空。尚未執行任何 Supabase policy/schema/data 變更；若採匿名 SELECT policy 或安全 view，需使用者先核准。
- PR #7 維持 Draft／Open；未合併 main、未部署 Production、未修改 v0.3 權重或策略規則。


## 2026-12-07｜Session 037：開通三張市場資料表唯讀權限，完成真實個股 40 分分項驗證

- Session：[Session 037](SESSION_LOGS/2026-12-07-session-037.md)。
- 依使用者核准，在 Supabase 專案 `jtubwbybyzyiyohromgc` 對 stock_master、daily_prices、institutional_flows 保留 RLS，對 anon 先 revoke all 再僅 grant SELECT，並各建一條 anon SELECT policy；anon INSERT／UPDATE／DELETE 均 false。未修改資料列、authenticated／service_role 權限或 Production。
- 新增可重現 migration：`supabase/migrations/20261207110000_public_market_tables_anon_select_rls.sql`。
- SQL 以 `SET LOCAL ROLE anon` 驗證可見筆數：stock_master 2、daily_prices 1,752、institutional_flows 47,008。Preview `/api/research` 也不再誤判這三張表為 0；正確回報月營收 0、估值與產業快照缺表、PIT／全市場覆蓋未認證，因此維持 503／source_incomplete／scoring_enabled=false。
- 透過真實 Preview API 以 2026-12-04 為資料日測試 2330、3105，兩檔歷史行情各 64 筆，Inst5 5/5、Inst20 20/20 完整。依既有前端函式計算：2330 技術 13/20、法人 8/20、小計 21/40；3105 技術 13/20、法人 18/20、小計 31/40。這些是兩個已驗證分項，不是正式 100 分總分或買賣訊號。
- 更新首頁資料就緒狀態，法人構面改為「部分資料」，說明可用 40 分分項與其餘 60 分未接通／未認證狀態。
- 最新程式 commit `beee96d48806cd9567618a8dddf095d6f62a0bd5`；Actions run #823（push）、#824（pull_request）之 tests 與 security-master-live 均 completed／success。
- 最新 Preview 部署遭 Vercel HTTP 402 `api-deployments-free-per-day`，需等每日額度重置；既有 Preview 已驗證資料權限與 API，UI 文案新 commit 尚待 Preview 部署。
- PR #7 維持 Draft／Open；未合併 main、未部署 Production、未修改 v0.3 權重或策略規則。


## 2026-12-07｜v1.3 專案識別與接續口令導入

- Session：[v1.3 handoff](SESSION_LOGS/2026-12-07-session-v1.3-handoff.md)。
- 新增 `docs/PROJECT_REGISTRY.md`，登錄 Project ID `TW-SWING`、正式專案名稱及工作線。
- 文件分支：`chore/v1.3-project-handoff`，基於 `feature/s0-integrated-delivery`。
- 本次僅導入治理文件；未修改產品程式、資料庫或部署設定，未合併／部署。
- 下一步：核對穩定基準及 2330／3105 回歸案例，補完三層紀錄後建立 Draft PR。
