"""Market-specific industry code labels transcribed from exchange references.

This dictionary is deliberately separate by market. Unknown codes remain
unmapped; callers must not infer a label from the ticker symbol.
"""
TWSE_INDUSTRY_NAMES = {
    "01": "水泥工業", "02": "食品工業", "03": "塑膠工業", "04": "紡織纖維",
    "05": "電機機械", "06": "電器電纜", "08": "玻璃陶瓷", "09": "造紙工業",
    "10": "鋼鐵工業", "11": "橡膠工業", "12": "汽車工業", "14": "建材營造",
    "15": "航運業", "16": "觀光餐旅", "17": "金融保險", "18": "貿易百貨",
    "19": "綜合", "20": "其他", "21": "化學工業", "22": "生技醫療業",
    "23": "油電燃氣業", "24": "半導體業", "25": "電腦及週邊設備業",
    "26": "光電業", "27": "通信網路業", "28": "電子零組件業",
    "29": "電子通路業", "30": "資訊服務業", "31": "其他電子業",
    "32": "文化創意業", "33": "農業科技業", "35": "綠能環保",
    "36": "數位雲端", "37": "運動休閒", "38": "居家生活", "80": "管理股票",
}

TPEX_INDUSTRY_NAMES = {
    "02": "食品工業", "03": "塑膠工業", "04": "紡織纖維", "05": "電機機械",
    "06": "電器電纜", "08": "玻璃陶瓷", "10": "鋼鐵工業", "11": "橡膠工業",
    "14": "建材營造", "15": "航運業", "16": "觀光餐旅", "17": "金融業",
    "20": "其他", "21": "化學工業", "22": "生技醫療", "23": "油電燃氣業",
    "24": "半導體業", "25": "電腦及週邊設備業", "26": "光電業",
    "27": "通信網路業", "28": "電子零組件業", "29": "電子通路業",
    "30": "資訊服務業", "31": "其他電子業", "32": "文化創意業",
    "33": "農業科技業", "35": "綠能環保", "36": "數位雲端",
    "37": "運動休閒", "38": "居家生活", "80": "管理股票",
}

INDUSTRY_DICTIONARY_VERSION = "2026-12-06"


def industry_name(market: str, code: str | None) -> str | None:
    if code is None:
        return None
    dictionaries = {"TWSE": TWSE_INDUSTRY_NAMES, "TPEx": TPEX_INDUSTRY_NAMES}
    if market not in dictionaries:
        raise ValueError(f"unsupported market: {market}")
    return dictionaries[market].get(str(code).strip().zfill(2))
