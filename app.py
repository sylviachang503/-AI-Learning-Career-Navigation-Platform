import streamlit as st
import pandas as pd
import altair as alt

from main import (
    prepare_data,
    prepare_requirement,
    calculate_credits,
    calculate_progress,
    generate_study_plan
)

#圓圈百分比圖（甜甜圈圖）
def donut_chart(passed, studying, required, size=220, count_studying=True):

    passed = min(passed, required)
    studying = min(studying, max(required - passed, 0))
    remaining = max(required - passed - studying, 0)

    #中間百分比：count_studying=False 時只算已通過
    done = passed + studying if count_studying else passed
    percent = done / required * 100 if required else 0

    chart_df = pd.DataFrame(
        {
            "狀態": ["已通過", "修課中", "未完成"],
            "學分": [passed, studying, remaining],
            "順序": [1, 2, 3]
        }
    )

    ring = alt.Chart(chart_df).mark_arc(
        innerRadius=size * 0.29,
        outerRadius=size * 0.41
    ).encode(
        theta=alt.Theta("學分:Q", stack=True),
        order=alt.Order("順序:Q"),
        color=alt.Color(
            "狀態:N",
            scale=alt.Scale(
                domain=["已通過", "修課中", "未完成"],
                range=["#2E7D32", "#F9A825", "#E0E0E0"]
            ),
            legend=None
        ),
        tooltip=["狀態", "學分"]
    )

    center_text = alt.Chart(
        pd.DataFrame({"文字": [f"{percent:.0f}%"]})
    ).mark_text(
        fontSize=size * 0.14,
        fontWeight="bold"
    ).encode(
        text="文字:N"
    )

    return (ring + center_text).properties(
        width=size,
        height=size
    )

#頁面標題
st.title(
    "AI Learning & Career Navigation Platform"
)

st.write(
    "中央大學智慧修課規劃與畢業分析系統"
)

#使用者輸入
department = st.selectbox(
    "請選擇科系",
    [
        "電機系",
        "企管系",
        "生科系"
    ]
)

grade = st.selectbox(
    "請選擇目前年級",
    [
        "大一",
        "大二",
        "大三",
        "大四"
    ]
)

direction_status = st.selectbox(
    "是否已決定未來方向",
    [
        "已有方向",
        "尚未決定"
    ]
)

#方向選擇
direction = None

direction_mapping = {

    "電機系": [
        "電子類別",
        "固態類別",
        "智慧系統類別",
        "電波類別"
    ],

    "生科系": [
        "細胞分子生物類別",
        "環境與生態演化類別",
        "生物醫學技術類別"
    ],

    "企管系": [
        "財務管理類別",
