import pandas as pd

# =========================
# 分類函式
# =========================

def get_course_type(domain):

    if domain == "共同必修":
        return "共同必修"

    if domain == "系定必修":
        return "系定必修"

    return "系選修"

def generate_study_plan(df, current_grade, direction):

    plan_df = df[
        df["狀態"] == "未修"
    ].copy()

    plan_df.loc[
        plan_df["最早修習年級"] < current_grade,
        "規劃年級"
    ] = current_grade

    plan_df.loc[
        plan_df["最早修習年級"] < current_grade,
        "是否補修"
    ] = True

    plan_df = plan_df[
        (
            plan_df["領域"].str.contains(
                direction,
                na=False
            )
        )
        |
        (
            plan_df["領域"] == "共同必修"
        )
        |
        (
            plan_df["領域"] == "系定必修"
        )
    ]

    plan_df = plan_df.sort_values(
        by=[
            "最早修習年級",
            "學期"
        ]
    )

    return plan_df

# =========================
# 畢業條件函式
# =========================

def prepare_requirement(excel_file):

    requirement_df = pd.read_excel(
        excel_file,
        sheet_name="畢業條件"
    )

    return requirement_df

# =========================
# 計算學分
# =========================

def calculate_credits(df, category):

    category_df = df[
        df["課程類別"] == category
    ]

    passed = category_df[
        category_df["狀態"] == "已通過"
    ]["學分"].sum()

    studying = category_df[
        category_df["狀態"] == "修課中"
    ]["學分"].sum()

    return passed, studying


# =========================
# 計算進度
# =========================

graduation_requirement = {
    "共同必修": 11,
    "系定必修": 55,
    "系選修": 39
}

def calculate_progress(required, passed, studying):

    remaining = max(
        required - passed - studying,
        0
    )

    completion_rate = (
        (passed + studying)
        / required
        * 100
    )

    completion_rate = min(
        completion_rate,
        100
    )

    return remaining, completion_rate

def prepare_data(excel_file):

    courses_df = pd.read_excel(
        excel_file,
        sheet_name="課程"
    )

    student_df = pd.read_excel(
        excel_file,
        sheet_name="學生A"
    )

    merged_df = pd.merge(
        courses_df,
        student_df.drop(columns=["課程名稱"]),
        on="課程代號"
    )

    merged_df["課程類別"] = (
        merged_df["領域"].apply(
            get_course_type
        )
    )

    merged_df["最早修習年級"] = pd.to_numeric(
        merged_df["最早修習年級"],
        errors="coerce"
    )

    merged_df["最早修習年級"] = (
        merged_df["最早修習年級"]
        .fillna(0)
    )

    merged_df["規劃年級"] = (
        merged_df["最早修習年級"]
    )

    merged_df["是否補修"] = False

    return merged_df