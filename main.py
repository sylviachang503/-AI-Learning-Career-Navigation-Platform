import pandas as pd

# =========================
# 分類函式
# =========================

def get_course_type(domain):

    if domain == "共同必修":
        return "共同必修"

    if domain == "系定必修":
        return "系定必修"

    return "專業選修"

def generate_study_plan(
    df,
    current_grade,
    direction
):

    plan_df = df[
        df["狀態"] == "未修"
    ].copy()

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

    plan_df = plan_df[
        plan_df["最早修習年級"]
        >= current_grade
    ]

    plan_df = plan_df.sort_values(
        by=[
            "最早修習年級",
            "學期"
        ]
    )

    return plan_df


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

    return remaining, completion_rate


# =========================
# 畢業門檻
# =========================

graduation_requirement = {
    "共同必修": 11,
    "系定必修": 55,
    "專業選修": 39
}


# =========================
# 讀取Excel
# =========================

excel_file = "114-2、115-1中央電機系課程表.xlsx"

courses_df = pd.read_excel(
    excel_file,
    sheet_name="課程"
)

student_df = pd.read_excel(
    excel_file,
    sheet_name="學生A"
)


# =========================
# 合併資料
# =========================

merged_df = pd.merge(
    courses_df,
    student_df,
    on="課程代號"
)

merged_df["課程類別"] = merged_df["領域"].apply(
    get_course_type
)


# =========================
# Dashboard
# =========================

print("\n===== 畢業進度分析 =====\n")

for category, required in graduation_requirement.items():

    passed, studying = calculate_credits(
        merged_df,
        category
    )

    remaining, completion_rate = calculate_progress(
        required,
        passed,
        studying
    )

    print(f"{category}")
    print(f"需求學分：{required}")
    print(f"已完成：{passed}")
    print(f"修課中：{studying}")
    print(f"還差：{remaining}")
    print(f"完成率：{completion_rate:.1f}%")
    print("-" * 30)

print("\n===== 修課規劃 =====\n")

current_grade = 2

direction = "智慧系統類別"

study_plan = generate_study_plan(
    merged_df,
    current_grade,
    direction
)

for grade in sorted(
    study_plan["最早修習年級"].unique()
):

    grade_df = study_plan[
        study_plan["最早修習年級"]
        == grade
    ]

    print(f"\n大{grade}")

    for semester in ["上", "下"]:

        semester_df = grade_df[
            grade_df["學期"]
            == semester
        ]

        if len(semester_df) == 0:
            continue

        print(f"\n{semester}學期")

        for _, row in semester_df.iterrows():

            print(
                f" - {row['課程名稱_x']}"
            )