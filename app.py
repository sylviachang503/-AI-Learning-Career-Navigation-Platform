import streamlit as st
import pandas as pd

from main import (
    prepare_data,
    prepare_requirement,
    calculate_credits,
    calculate_progress,
    generate_study_plan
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

if direction_status == "已有方向":

    direction = st.selectbox(
        "請選擇方向",
        [
            "電子類別",
            "固態類別",
            "智慧系統類別",
            "電波類別"
        ]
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

        total_required += required
        total_passed += passed
        total_studying += studying
        total_remaining += remaining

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

    total_completion_rate = (
        (total_passed + total_studying)
        / total_required
        * 100
    )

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

    col1, col2 = st.columns(2)

    with col1:
        st.metric(
            "整體完成率",
            f"{total_completion_rate:.1f}%"
        )

    with col2:
        st.metric(
            "距離畢業還差",
            f"{total_remaining} 學分"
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

    grade_mapping = {
        "大一": 1,
        "大二": 2,
        "大三": 3,
        "大四": 4
    }

    current_grade = grade_mapping[grade]

    if direction is not None:
        #原本修課規則
        study_plan = generate_study_plan(
            merged_df,
            current_grade,
            direction
        )
        
        # st.dataframe(
        #     study_plan[
        #         [
        #             "課程名稱",
        #             "最早修習年級",
        #             "學期",
        #             "領域"
        #         ]
        #     ]
        # )
        
        for grade in sorted(
            study_plan["最早修習年級"].unique()
        ):

            st.subheader(
                f"大{grade}"
            )

            grade_df = study_plan[
                study_plan["最早修習年級"]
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

                    st.write(
                        f"• {row['課程名稱']}"
                    )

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
        
        st.subheader("大二")
        col1, col2, col3, col4 = st.columns(4)
        all_directions = [
            "電子類別",
            "固態類別",
            "智慧系統類別",
            "電波類別"
        ]

        with col1:
            field_courses = merged_df[
                (merged_df["領域"] == "電子類別")
                &
                (merged_df["狀態"] == "未修")
                &
                (merged_df["最早修習年級"] == 2)
            ]

            with st.expander(
                f"電子類別 ({len(field_courses)}門)"):

                    for _, row in field_courses.iterrows():

                        st.write(
                            row["課程名稱"]
                        )

        with col2:
            field_courses = merged_df[
                (merged_df["領域"] == "固態類別")
                &
                (merged_df["狀態"] == "未修")
                &
                (merged_df["最早修習年級"] == 2)
            ]

            with st.expander(
                f"固態類別 ({len(field_courses)}門)"):

                    for _, row in field_courses.iterrows():

                        st.write(
                            row["課程名稱"]
                        )

        with col3:
            field_courses = merged_df[
                (merged_df["領域"] == "智慧系統類別")
                &
                (merged_df["狀態"] == "未修")
                &
                (merged_df["最早修習年級"] == 2)
            ]

            with st.expander(
                f"智慧系統類別 ({len(field_courses)}門)"):

                    for _, row in field_courses.iterrows():

                        st.write(
                            row["課程名稱"]
                        )

        with col4:
            field_courses = merged_df[
                (merged_df["領域"] == "電波類別")
                &
                (merged_df["狀態"] == "未修")
                &
                (merged_df["最早修習年級"] == 2)
            ]

            with st.expander(
                f"電波類別 ({len(field_courses)}門)"):

                    for _, row in field_courses.iterrows():

                        st.write(
                            row["課程名稱"]
                        )

        # if department == "電機系":

        #     all_directions = [
        #         "電子類別",
        #         "固態類別",
        #         "智慧系統類別",
        #         "電波類別"
        #     ]

        #     for field in all_directions:

        #         field_courses = merged_df[
        #             (merged_df["領域"] == field)
        #             &
        #             (merged_df["狀態"] == "未修")
        #         ]

        #         with st.expander(
        #             f"{field}（{len(field_courses)}門）"
        #         ):

        #             for _, row in field_courses.iterrows():

        #                 st.write(
        #                     f"• {row['課程名稱']}"
        #                 )