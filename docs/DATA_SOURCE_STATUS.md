# 官方資料來源狀態

更新日期：2026-12-06

| 市場 | 資料集 | 官方端點 | 目前狀態 |
|---|---|---|---|
| 上市（TWSE） | 每日行情快照 | `https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL` | 官方 Swagger 可查；本執行環境尚無法完成即時 HTTP 實測 |
| 上櫃（TPEx） | 每日行情快照 | `https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes` | 官方 Swagger 可查；本執行環境尚無法完成即時 HTTP 實測 |
| 上櫃（TPEx） | 三大法人日買賣 | `https://www.tpex.org.tw/openapi/v1/tpex_3insti_daily_trading` | 官方 Swagger 可查；本執行環境尚無法完成即時 HTTP 實測 |
| 上市（TWSE） | 市場指數 | `https://openapi.twse.com.tw/v1/exchangeReport/MI_INDEX` | 官方 Swagger 可查；本執行環境尚無法完成即時 HTTP 實測 |

## 上線判準
資料來源在正式啟用前，必須完成真實回應取得、欄位結構檢查、交易日期檢查、資料筆數檢查及異常值檢查。不可將 Swagger 文件中存在端點，等同於程式已成功串接。

## 品質管理
- 不將缺值補成 0，不以推估值填補必要欄位。
- 個股任一必要資料錯誤、缺漏或無法確認，該股排除於評分與排名之外。
- 單一股票排除不得中斷整批作業。
- 顯示忽略股數與排除原因供稽核。
- 不設資料品質分數、不用品質扣分取代排除。
