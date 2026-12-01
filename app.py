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
        "行銷管理類別",
        "資訊管理類別",
        "人力資源管理類別",
        "科技與生產管理類別",
        "策略管理類別"
    ]

}

if direction_status == "已有方向":

    direction = st.selectbox(

        "請選擇方向",

        direction_mapping[department]
    )

    st.write(
        f"目前方向：{direction}"
    )

else:

    st.info(
        "將於分析結果中顯示各領域課程供參考。"
    )

#選擇excel(科系檔案對應)
department_files = {
    "電機系": "data/EE.xlsx",
    "企管系": "data/BA.xlsx",
    "生科系": "data/LS.xlsx"
}

excel_file = department_files[department]

#分析按鈕
analyze_button = st.button(
    "開始分析"
)

#分析結果
if analyze_button:

    st.success("分析開始！")

    merged_df = prepare_data(excel_file)

    grade_mapping = {
        "大一": 1,
        "大二": 2,
        "大三": 3,
        "大四": 4
    }

    current_grade = grade_mapping[grade]

    if current_grade == 1:

        merged_df.loc[
            merged_df["狀態"].isin(
                ["已通過", "修課中"]
            ),
            "狀態"
        ] = "未修"

        merged_df["是否補修"] = False

        merged_df["規劃年級"] = (
            merged_df["最早修習年級"]
        )

    requirement_df = prepare_requirement(
        excel_file
    )

    requirement = requirement_df.iloc[0]

    #畢業分析
    graduation_requirement = {
        "共同必修": requirement["共同必修\n(不含通識)"],
        "系定必修": requirement["系定必修"],
        "系選修": requirement["系選修"]
    }

    st.header("畢業進度分析")

    dashboard_data = []
    donut_data = []

    total_required = 0
    total_passed = 0
    total_studying = 0
    total_remaining = 0

    for category, required in graduation_requirement.items():

        passed, studying = calculate_credits(
            merged_df,
            category
        )

        remaining, completion_rate = (
            calculate_progress(
                required,
                passed,
                studying
            )
        )

        effective_passed = min(
            passed,
            required
        )

        effective_studying = min(
            studying,
            max(required - effective_passed, 0)
        )

        total_required += required
        total_passed += effective_passed
        total_studying += effective_studying
        total_remaining += remaining

        donut_data.append(
            (category, passed, studying, required)
        )

        dashboard_data.append(
            {
                "類別": category,
                "畢業要求": required,
                "已通過": passed,
                "修課中": studying,
                "還差": remaining,
                "完成率": f"{completion_rate:.1f}%"
            }
        )

    total_completion_rate = (total_passed / total_required * 100)

    dashboard_data.append(
        {
            "類別": "總計",
            "畢業要求": total_required,
            "已通過": total_passed,
            "修課中": total_studying,
            "還差": total_remaining,
            "完成率": f"{total_completion_rate:.1f}%"
        }
    )

    dashboard_df = pd.DataFrame(
        dashboard_data
    ).reset_index(drop=True)

    #整體完成度圓圈圖
    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("**整體畢業完成度**")
        st.altair_chart(
            donut_chart(
                total_passed,
                total_studying,
                total_required,
                size=240,
                count_studying=False
            )
        )

    with col2:
        st.metric(
            "已通過學分",
            f"{total_passed} / {total_required}"
        )
        st.metric(
            "修課中學分",
            f"{total_studying}"
        )
        st.metric(
            "距離畢業還差",
            f"{total_remaining} 學分"
        )
        st.caption(
            "🟩 已通過　🟨 修課中　⬜ 未完成"
        )

    #各類別完成度圓圈圖
    st.subheader(
        "各類別完成度"
    )

    category_cols = st.columns(
        len(donut_data)
    )

    for col, (category, passed, studying, required) in zip(
        category_cols,
        donut_data
    ):

        with col:
            st.markdown(f"**{category}**")
            st.altair_chart(
                donut_chart(
                    passed,
                    studying,
                    required,
                    size=160
                )
            )
            st.caption(
                f"{min(passed + studying, required)} / {required} 學分"
            )

    st.subheader(
        "畢業進度總覽"
    )

    st.dataframe(
        dashboard_df,
        use_container_width=True,
        hide_index=True
    )

    #修課規劃
    st.header("修課規劃")

    intro_data = [
        {
            "類別": "電子類別",
            "核心特色": "電路設計、IC設計",
            "未來方向": "IC設計工程師"
        },
        {
            "類別": "固態類別",
            "核心特色": "材料、半導體",
            "未來方向": "製程工程師"
        },
        {
            "類別": "智慧系統類別",
            "核心特色": "AI、控制",
            "未來方向": "AI工程師"
        },
        {
            "類別": "電波類別",
            "核心特色": "通訊、天線",
            "未來方向": "RF工程師"
        }
    ]

    if current_grade > 1:

        merged_df.loc[
            (
                merged_df["狀態"] == "未修"
            )
            &
            (
                merged_df["最早修習年級"]
                < current_grade
            ),
            "規劃年級"
        ] = current_grade

        merged_df.loc[
            (
                merged_df["狀態"] == "未修"
            )
            &
            (
                merged_df["最早修習年級"]
                < current_grade
            ),
            "是否補修"
        ] = True

    if direction is not None:
        #原本修課規則
        study_plan = generate_study_plan(
            merged_df,
            current_grade,
            direction
        )

        grade_name = {
            1: "大一",
            2: "大二",
            3: "大三",
            4: "大四"
        }
        
        for grade in sorted(study_plan["規劃年級"].unique()):

            st.subheader(
                grade_name[int(grade)]
            )

            grade_df = study_plan[
                study_plan["規劃年級"]
                == grade
            ]

            for semester in ["上", "下"]:

                semester_df = grade_df[
                    grade_df["學期"]
                    == semester
                ]

                if len(semester_df) == 0:
                    continue

                st.write(
                    f"### {semester}學期"
                )

                for _, row in semester_df.iterrows():

                    if row["是否補修"]:
                        st.write(f"• {row['課程名稱']} 【補修】")
                    else:
                        st.write(f"• {row['課程名稱']}")

            st.divider()
    else:
        intro_df = pd.DataFrame(
            intro_data
        )
        
        st.subheader(
            "方向介紹"
        )
        
        st.dataframe(
            intro_df,
            use_container_width=True,
            hide_index=True
        )
        
        #共同課程

        grade_name = {
            1: "大一",
            2: "大二",
            3: "大三",
            4: "大四"
        }

        for target_grade in [1, 2, 3, 4]:
            grade_courses = merged_df[
                (merged_df["狀態"] == "未修")
                &
                (merged_df["規劃年級"] == target_grade)
            ]

            for semester in ["上", "下"]:

                semester_courses = grade_courses[
                    grade_courses["學期"] == semester
                ]

                if len(semester_courses) == 0:
                    continue

                st.subheader(
                    f"{grade_name[target_grade]}{semester}"
                )
                    

                core_courses = semester_courses[
                    semester_courses["領域"].isin(
                        ["共同必修", "系定必修"]
                    )
                ]

                if target_grade == 1:

                    for _, row in core_courses.iterrows():

                        if row["是否補修"]:
                            st.write(f"• {row['課程名稱']} 【補修】")
                        else:
                            st.write(f"• {row['課程名稱']}")

                    st.divider()

                    continue
                
                #領域課程

                for _, row in core_courses.iterrows():

                    if row["是否補修"]:
                        st.write(f"• {row['課程名稱']} 【補修】")
                    else:
                        st.write(f"• {row['課程名稱']}")

                all_directions = direction_mapping[
                    department
                ]
                
                cols = st.columns(
                    len(all_directions)
                )
                for col, direction_name in zip(cols, all_directions):

                    with col:

                        field_courses = semester_courses[
                            semester_courses["領域"]
                            == direction_name
                        ]

                        with st.expander(
                            f"{direction_name} ({len(field_courses)}門)"
                        ):

                            for _, row in field_courses.iterrows():

                                if row["是否補修"]:

                                    st.write(
                                        f"• {row['課程名稱']} 【補修】"
                                    )

                                else:

                                    st.write(
                                        f"• {row['課程名稱']}"
                                    )
