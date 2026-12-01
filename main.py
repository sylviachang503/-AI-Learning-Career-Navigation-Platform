from pathlib import Path
import pandas as pd

# =========================
# 科系設定與方向資料
# =========================

DEPARTMENT_CONFIG = {
    "電機系": {
        "file": "EE.xlsx",
        "directions": [
            "電子類別",
            "固態類別",
            "智慧系統類別",
            "電波類別",
        ],
        "direction_aliases": {},
        "intro_data": [
            {
                "類別": "電子類別",
                "核心特色": "電路設計、IC設計、數位與類比系統",
                "未來方向": "IC設計工程師、系統應用工程師",
            },
            {
                "類別": "固態類別",
                "核心特色": "材料物理、半導體元件與製程",
                "未來方向": "半導體製程工程師、元件研發工程師",
            },
            {
                "類別": "智慧系統類別",
                "核心特色": "AI、機器學習、控制與訊號處理",
                "未來方向": "AI工程師、機器人/控制演算法工程師",
            },
            {
                "類別": "電波類別",
                "核心特色": "無線通訊、電磁波、射頻與天線",
                "未來方向": "RF工程師、通訊系統工程師",
            },
        ],
    },
    "企管系": {
        "file": "BA.xlsx",
        "directions": [
            "行銷管理類別",
            "財務管理類別",
            "人力資源管理類別",
            "資訊管理類別",
            "科技與生產管理類別",
            "策略管理類別",
        ],
        "direction_aliases": {
            "策略管理類別": ["策略管理類別", "管策略理類別"],
        },
        "intro_data": [
            {
                "類別": "行銷管理類別",
                "核心特色": "品牌策略、消費者行為、數位行銷",
                "未來方向": "行銷企劃、品牌經理、產品經理(PM)",
            },
            {
                "類別": "財務管理類別",
                "核心特色": "企業財務、投資分析、風險管理",
                "未來方向": "財務分析師、金融儲備幹部(MA)",
            },
            {
                "類別": "人力資源管理類別",
                "核心特色": "組織行為、人才招募與績效發展",
                "未來方向": "HRBP、人資顧問、組織發展專員",
            },
            {
                "類別": "資訊管理類別",
                "核心特色": "ERP系統、商業智慧、資料分析",
                "未來方向": "商業分析師(BA)、ERP顧問、資訊專案管理",
            },
            {
                "類別": "科技與生產管理類別",
                "核心特色": "供應鏈管理、作業研究、品質管理",
                "未來方向": "供應鏈管理師、營運管理工程師",
            },
            {
                "類別": "策略管理類別",
                "核心特色": "企業競爭策略、創新創業、經營分析",
                "未來方向": "管理顧問、企業策略幕僚、創業者",
            },
        ],
    },
    "生科系": {
        "file": "LS.xlsx",
        "directions": [
            "細胞分子生物類別",
            "生物醫學技術類別",
            "環境與生態演化類別",
        ],
        "direction_aliases": {},
        "intro_data": [
            {
                "類別": "細胞分子生物類別",
                "核心特色": "分子生物學、細胞調控、基因體與幹細胞",
                "未來方向": "生醫研究員、分子檢測研發人員",
            },
            {
                "類別": "生物醫學技術類別",
                "核心特色": "免疫學、生技製藥、轉譯醫學與診斷",
                "未來方向": "生技製藥研發、臨床試驗專員(CRA)",
            },
            {
                "類別": "環境與生態演化類別",
                "核心特色": "生態學、生物多樣性、保育與演化生物學",
                "未來方向": "生態保育專家、環境評估顧問、研究人員",
            },
        ],
    },
}

STATUS_NORMALIZATION = {
    "已通過": "已通過",
    "已修課": "已通過",
    "修課中": "修課中",
    "未修": "未修",
}

GRADE_LABELS = {
    1: "大一",
    2: "大二",
    3: "大三",
    4: "大四",
    99: "不分年級",
}


def resolve_excel_path(filename_or_path):
    """解析 Excel 檔案路徑，支援同目錄與 data/ 子目錄。"""
    p = Path(filename_or_path)
    if p.exists():
        return p

    base_dir = Path(__file__).resolve().parent
    candidates = [
        base_dir / p.name,
        base_dir / filename_or_path,
        base_dir / "data" / p.name,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate

    raise FileNotFoundError(
        f"找不到資料檔案：{filename_or_path}（已搜尋 {base_dir} 與 {base_dir / 'data'}）"
    )


def _find_sheet_name(excel_path, preferred_names, fallback_index=None):
    """根據候選名稱尋找工作表，避免不同科系工作表命名差異導致報錯。"""
    with pd.ExcelFile(excel_path) as xls:
        sheet_names = xls.sheet_names

    for name in preferred_names:
        if name in sheet_names:
            return name

    if fallback_index is not None and 0 <= fallback_index < len(sheet_names):
        return sheet_names[fallback_index]

    raise ValueError(f"在 {excel_path} 中找不到工作表：{preferred_names}（現有：{sheet_names}）")


def _parse_grade_sort_key(value):
    """將年級值轉為可排序的整數鍵值，'不分年級' 排在最後 (99)。"""
    if pd.isna(value):
        return 99
    text = str(value).strip()
    if text == "不分年級":
        return 99
    try:
        return int(float(text))
    except ValueError:
        return 99


def get_direction_keywords(direction, department=None):
    """取得方向對應的資料表比對關鍵字（處理 Excel 欄位中可能的名稱變體）。"""
    if not direction:
        return []
    if department and department in DEPARTMENT_CONFIG:
        aliases = DEPARTMENT_CONFIG[department].get("direction_aliases", {})
        if direction in aliases:
            return aliases[direction]
    if direction == "策略管理類別":
        return ["策略管理類別", "管策略理類別"]
    return [direction]


def match_direction_series(domain_series, direction, department=None):
    """檢查課程領域欄位是否符合指定方向。"""
    keywords = get_direction_keywords(direction, department)
    if not keywords:
        return pd.Series(False, index=domain_series.index)
    series_str = domain_series.fillna("").astype(str)
    mask = pd.Series(False, index=domain_series.index)
    for kw in keywords:
        mask = mask | series_str.str.contains(kw, regex=False)
    return mask


# =========================
# 分類函式
# =========================

def get_course_type(domain):
    if pd.isna(domain):
        return "系選修"

    domain_str = str(domain).strip()

    if "共同必修" in domain_str:
        return "共同必修"

    if "系定必修" in domain_str:
        return "系定必修"

    return "系選修"


def generate_study_plan(df, current_grade, direction, department=None):
    plan_df = df[df["狀態"] == "未修"].copy()

    direction_mask = match_direction_series(plan_df["領域"], direction, department)
    required_mask = plan_df["課程類別"].isin(["共同必修", "系定必修"])
    plan_df = plan_df[direction_mask | required_mask].copy()

    plan_df["_年級排序"] = plan_df["最早修習年級"].apply(_parse_grade_sort_key)
    plan_df["_學期排序"] = plan_df["學期"].map({"上": 0, "下": 1}).fillna(2)

    # 包含大於等於目前年級的課程，以及「不分年級」(99) 課程
    plan_df = plan_df[plan_df["_年級排序"] >= current_grade]

    plan_df = plan_df.sort_values(
        by=["_年級排序", "_學期排序", "課程名稱"]
    ).reset_index(drop=True)

    return plan_df


# =========================
# 畢業條件函式
# =========================

def prepare_requirement(excel_file):
    excel_path = resolve_excel_path(excel_file)
    sheet_name = _find_sheet_name(
        excel_path,
        preferred_names=["畢業條件", "畢業門檻"],
        fallback_index=2,
    )

    requirement_df = pd.read_excel(excel_path, sheet_name=sheet_name)

    # 統一欄位名稱，避免電機系「專業選修(最低)」與其他系「系選修」不一致
    if "系選修" not in requirement_df.columns and "專業選修(最低)" in requirement_df.columns:
        requirement_df["系選修"] = requirement_df["專業選修(最低)"]

    if "共同必修\n(不含通識)" not in requirement_df.columns:
        for col in requirement_df.columns:
            if "共同必修" in str(col):
                requirement_df["共同必修\n(不含通識)"] = requirement_df[col]
                break

    return requirement_df


# =========================
# 計算學分
# =========================

def calculate_credits(df, category):
    category_df = df[df["課程類別"] == category]

    passed = category_df[category_df["狀態"] == "已通過"]["學分"].sum()
    studying = category_df[category_df["狀態"] == "修課中"]["學分"].sum()

    return int(passed), int(studying)


# =========================
# 計算進度
# =========================

graduation_requirement = {
    "共同必修": 11,
    "系定必修": 55,
    "系選修": 39,
}


def calculate_progress(required, passed, studying):
    required = float(required) if pd.notna(required) else 0.0
    remaining = max(required - passed - studying, 0)

    if required <= 0:
        completion_rate = 100.0
    else:
        completion_rate = min((passed + studying) / required * 100, 100.0)

    return int(remaining), completion_rate


def prepare_data(excel_file):
    excel_path = resolve_excel_path(excel_file)

    courses_sheet = _find_sheet_name(
        excel_path,
        preferred_names=["課程"],
        fallback_index=0,
    )
    student_sheet = _find_sheet_name(
        excel_path,
        preferred_names=["學生A", "同學A"],
        fallback_index=1,
    )

    courses_df = pd.read_excel(excel_path, sheet_name=courses_sheet)
    student_df = pd.read_excel(excel_path, sheet_name=student_sheet)

    # 去除重複資料，避免 merge 產生重複列導致學分重複計算
    courses_df = courses_df.drop_duplicates(
        subset=["課程代號", "學期"], keep="first"
    ).copy()

    student_cols = [c for c in student_df.columns if c != "課程名稱"]
    student_df = student_df[student_cols].drop_duplicates(
        subset=["課程代號"], keep="first"
    ).copy()

    merged_df = pd.merge(
        courses_df,
        student_df,
        on="課程代號",
        how="left",
    )

    merged_df["學分"] = pd.to_numeric(merged_df["學分"], errors="coerce").fillna(0)
    merged_df["狀態"] = (
        merged_df["狀態"]
        .fillna("未登錄")
        .astype(str)
        .str.strip()
        .map(lambda s: STATUS_NORMALIZATION.get(s, s))
    )
    merged_df["課程類別"] = merged_df["領域"].apply(get_course_type)
    merged_df["年級排序"] = merged_df["最早修習年級"].apply(_parse_grade_sort_key)

    return merged_df
