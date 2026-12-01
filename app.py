import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

from main import (
    DEPARTMENT_CONFIG,
    GRADE_LABELS,
    calculate_credits,
    calculate_progress,
    generate_study_plan,
    match_direction_series,
    prepare_data,
    prepare_requirement,
)

# =========================
# 頁面設定與樣式
# =========================

st.set_page_config(
    page_title="AI Learning & Career Navigation Platform",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 3.2rem;
        padding-bottom: 1.5rem;
    }
    .ai-header-badge {
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        background-color: rgba(16, 185, 129, 0.14);
        color: #10b981;
        margin-bottom: 0.5rem;
    }
    .ai-header-badge-warn {
        display: inline-block;
        padding: 0.2rem 0.65rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        background-color: rgba(239, 68, 68, 0.14);
        color: #ef4444;
        margin-bottom: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).resolve().parent
API_KEY_FILE = BASE_DIR / "API key.txt"

AVAILABLE_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
]

GRADE_MAPPING = {
    "大一": 1,
    "大二": 2,
    "大三": 3,
    "大四": 4,
}


# =========================
# 資料與 API 輔助函式
# =========================

@st.cache_data(show_spinner=False)
def load_department_bundle(excel_file: str):
    merged_df = prepare_data(excel_file)
    requirement_df = prepare_requirement(excel_file)
    return merged_df, requirement_df


def load_api_key() -> str:
    if API_KEY_FILE.exists():
        key = API_KEY_FILE.read_text(encoding="utf-8").strip()
        if key:
            return key
    return os.environ.get("GEMINI_API_KEY", "").strip()


@st.cache_resource(show_spinner=False)
def get_genai_client(api_key: str):
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(attempts=2)
        ),
    )


def compute_graduation_summary(merged_df: pd.DataFrame, requirement: pd.Series):
    graduation_requirement = {
        "共同必修": int(requirement["共同必修\n(不含通識)"]),
        "系定必修": int(requirement["系定必修"]),
        "系選修": int(requirement["系選修"]),
    }

    dashboard_data = []
    total_required = 0
    total_passed = 0
    total_studying = 0
    total_remaining = 0

    for category, required in graduation_requirement.items():
        passed, studying = calculate_credits(merged_df, category)
        remaining, completion_rate = calculate_progress(required, passed, studying)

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
                "完成率": f"{completion_rate:.1f}%",
            }
        )

    total_completion_rate = (
        max(total_required - total_remaining, 0) / total_required * 100
        if total_required > 0
        else 100.0
    )

    dashboard_data.append(
        {
            "類別": "總計",
            "畢業要求": total_required,
            "已通過": total_passed,
            "修課中": total_studying,
            "還差": total_remaining,
            "完成率": f"{total_completion_rate:.1f}%",
        }
    )

    return dashboard_data, total_completion_rate, total_remaining


# =========================
# 圓圈百分比圖（甜甜圈圖）
# =========================

def donut_chart(passed, studying, required, size=220, percent=None):
    passed = min(passed, required)
    studying = min(studying, max(required - passed, 0))
    remaining = max(required - passed - studying, 0)

    # 中間百分比：未指定時以「已通過＋修課中」計算
    if percent is None:
        percent = (passed + studying) / required * 100 if required else 0

    chart_df = pd.DataFrame(
        {
            "狀態": ["已通過", "修課中", "未完成"],
            "學分": [passed, studying, remaining],
            "順序": [1, 2, 3],
        }
    )

    ring = alt.Chart(chart_df).mark_arc(
        innerRadius=size * 0.29,
        outerRadius=size * 0.41,
    ).encode(
        theta=alt.Theta("學分:Q", stack=True),
        order=alt.Order("順序:Q"),
        color=alt.Color(
            "狀態:N",
            scale=alt.Scale(
                domain=["已通過", "修課中", "未完成"],
                range=["#2E7D32", "#F9A825", "#E0E0E0"],
            ),
            legend=None,
        ),
        tooltip=["狀態", "學分"],
    )

    center_text = alt.Chart(
        pd.DataFrame({"文字": [f"{percent:.0f}%"]})
    ).mark_text(
        fontSize=size * 0.14,
        fontWeight="bold",
    ).encode(
        text="文字:N"
    )

    return (ring + center_text).properties(width=size, height=size)


def build_student_context(
    department: str,
    grade: str,
    direction_status: str,
    direction: str | None,
    requirement: pd.Series,
    dashboard_data: list[dict],
    merged_df: pd.DataFrame,
    current_grade: int,
) -> str:
    lines = [
        "你是中央大學「AI Learning & Career Navigation Platform」的專屬智慧修課與職涯顧問。",
        "請使用親切、清楚、有條理的繁體中文回答學生問題，並優先依據以下這位學生的真實修課與畢業條件資料提供建議：",
        "",
        f"【學生基本資訊】",
        f"- 科系：{department}（{requirement.get('系所', department)}）",
        f"- 目前年級：{grade}",
        f"- 未來方向狀態：{direction_status}" + (f"（目前選擇：{direction}）" if direction else ""),
        "",
        "【系統追蹤的畢業學分進度（共同必修 + 系定必修 + 系選修，已將「已通過」與「修課中」計入進度）】",
    ]
    for row in dashboard_data:
        lines.append(
            f"- {row['類別']}：要求 {row['畢業要求']} 學分｜已通過 {row['已通過']}｜修課中 {row['修課中']}｜還差 {row['還差']}｜完成率 {row['完成率']}"
        )
    lines.append(
        "（提醒：回答「距離畢業還差幾學分」時，請明確對齊上方總計的「還差」學分數，並補充說明系所畢業總學分另包含通識與自由選修。）"
    )

    extra_notes = []
    for col in ["畢業總學分", "通識學分", "體育(必修不計分)", "英語畢業門檻", "其他規定"]:
        if col in requirement.index and pd.notna(requirement[col]):
            extra_notes.append(f"{col}：{requirement[col]}")
    if extra_notes:
        lines.append("")
        lines.append("【其他畢業門檻】")
        lines.extend([f"- {note}" for note in extra_notes])

    studying_courses = merged_df[merged_df["狀態"] == "修課中"]["課程名稱"].tolist()
    if studying_courses:
        lines.append("")
        lines.append(f"【目前修課中課程】{', '.join(studying_courses[:15])}")

    if direction:
        plan_df = generate_study_plan(merged_df, current_grade, direction, department=department)
        if not plan_df.empty:
            lines.append("")
            lines.append(f"【建議後續修課清單（{direction}，前 25 門）】")
            for _, r in plan_df.head(25).iterrows():
                g_label = GRADE_LABELS.get(r["_年級排序"], str(r["最早修習年級"]))
                lines.append(
                    f"- {g_label}{r['學期']}｜{r['課程名稱']}（{int(r['學分'])}學分，{r['課程類別']}）"
                )
    else:
        dept_directions = DEPARTMENT_CONFIG[department]["directions"]
        lines.append("")
        lines.append(f"【本系可選專業方向】{', '.join(dept_directions)}")
        uncompleted_req = merged_df[
            (merged_df["狀態"] == "未修")
            & (merged_df["課程類別"].isin(["共同必修", "系定必修"]))
            & (merged_df["年級排序"] >= current_grade)
        ]
        if not uncompleted_req.empty:
            lines.append("【尚未修習的必修課程（前 15 門）】")
            for _, r in uncompleted_req.head(15).iterrows():
                g_label = GRADE_LABELS.get(r["年級排序"], str(r["最早修習年級"]))
                lines.append(f"- {g_label}{r['學期']}｜{r['課程名稱']}（{int(r['學分'])}學分）")

    lines.append("")
    lines.append("回答時請保持精簡實用，若推薦課程請標註年級、學期與學分。")
    return "\n".join(lines)


def ask_gemini(
    api_key: str,
    preferred_model: str,
    system_instruction: str,
    chat_history: list[dict],
) -> tuple[str, str]:
    """呼叫 Gemini API，若預設模型遇到 503/429 自動切換備援模型。"""
    client = get_genai_client(api_key)

    contents = []
    for msg in chat_history[-12:]:
        role = "user" if msg["role"] == "user" else "model"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])],
            )
        )

    candidate_models = [preferred_model] + [
        m for m in AVAILABLE_MODELS if m != preferred_model
    ]

    last_error = None
    for model_name in candidate_models:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.6,
                ),
            )
            reply_text = (response.text or "").strip()
            if reply_text:
                return reply_text, model_name
        except Exception as exc:
            last_error = exc
            err_msg = str(exc)
            if "503" in err_msg or "429" in err_msg or "UNAVAILABLE" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                continue
            raise

    raise RuntimeError(f"所有備援模型目前皆忙碌中，請稍後再試。（最後錯誤：{last_error}）")


# =========================
# Session State 初始化
# =========================

if "show_analysis" not in st.session_state:
    st.session_state["show_analysis"] = True

if "chat_messages" not in st.session_state:
    st.session_state["chat_messages"] = [
        {
            "role": "assistant",
            "content": (
                "你好！我是中央大學 **AI 智慧修課顧問** 🎓\n\n"
                "我已經同步讀取你左側選擇的科系、年級與修課進度。你可以直接問我：\n"
                "- 我距離畢業還差哪些學分或門檻？\n"
                "- 下學期推薦優先選哪些課？\n"
                "- 各個專業領域的特色與未來職涯方向是什麼？"
            ),
        }
    ]

if "pending_prompt" not in st.session_state:
    st.session_state["pending_prompt"] = None


# =========================
# 主版面：左側分析系統 + 右側 AI 聊天介面
# =========================

left_col, right_col = st.columns([1.45, 1], gap="large")

with left_col:
    st.title("🎓 AI Learning & Career Navigation Platform")
    st.caption("中央大學智慧修課規劃與畢業分析系統")

    # 使用者輸入區
    in_col1, in_col2, in_col3 = st.columns(3)

    with in_col1:
        department = st.selectbox(
            "請選擇科系",
            list(DEPARTMENT_CONFIG.keys()),
        )

    with in_col2:
        grade = st.selectbox(
            "請選擇目前年級",
            list(GRADE_MAPPING.keys()),
        )

    with in_col3:
        direction_status = st.selectbox(
            "是否已決定未來方向",
            ["已有方向", "尚未決定"],
        )

    dept_cfg = DEPARTMENT_CONFIG[department]
    direction = None

    if direction_status == "已有方向":
        direction = st.selectbox(
            "請選擇方向",
            dept_cfg["directions"],
        )
        st.write(f"目前方向：**{direction}**")
    else:
        st.info("將於分析結果中顯示各領域課程供參考。")

    excel_file = dept_cfg["file"]
    current_grade = GRADE_MAPPING[grade]

    # 載入資料（供左側分析與右側 AI 對話共用）
    try:
        merged_df, requirement_df = load_department_bundle(excel_file)
        requirement = requirement_df.iloc[0]
        dashboard_data, total_completion_rate, total_remaining = compute_graduation_summary(
            merged_df, requirement
        )
        data_loaded = True
    except Exception as exc:
        data_loaded = False
        st.error(f"讀取科系資料失敗：{exc}")

    analyze_button = st.button("開始分析", type="primary")
    if analyze_button:
        st.session_state["show_analysis"] = True

    if data_loaded and st.session_state["show_analysis"]:
        st.divider()
        st.header("📊 畢業進度分析")

        # 各類別學分（不含總計列），超過畢業要求的部分不計入圓圈圖
        category_rows = [row for row in dashboard_data if row["類別"] != "總計"]
        donut_total_required = 0
        donut_total_passed = 0
        donut_total_studying = 0
        for row in category_rows:
            req = row["畢業要求"]
            eff_passed = min(row["已通過"], req)
            eff_studying = min(row["修課中"], max(req - eff_passed, 0))
            donut_total_required += req
            donut_total_passed += eff_passed
            donut_total_studying += eff_studying

        # 整體完成度圓圈圖
        d_col1, d_col2 = st.columns([1, 1])
        with d_col1:
            st.markdown("**整體畢業完成度**")
            st.altair_chart(
                donut_chart(
                    donut_total_passed,
                    donut_total_studying,
                    donut_total_required,
                    size=240,
                    percent=total_completion_rate,
                )
            )
        with d_col2:
            st.metric("距離畢業還差", f"{total_remaining} 學分")
            st.metric("修課中學分", f"{donut_total_studying} 學分")
            total_grad_credits = requirement.get("畢業總學分", "-")
            st.metric("系所畢業總學分", f"{total_grad_credits} 學分")
            st.caption("🟩 已通過　🟨 修課中　⬜ 未完成")

        # 各類別完成度圓圈圖
        st.subheader("各類別完成度")
        category_cols = st.columns(len(category_rows))
        for col_widget, row in zip(category_cols, category_rows):
            with col_widget:
                st.markdown(f"**{row['類別']}**")
                st.altair_chart(
                    donut_chart(
                        row["已通過"],
                        row["修課中"],
                        row["畢業要求"],
                        size=160,
                    )
                )
                done = min(row["已通過"] + row["修課中"], row["畢業要求"])
                st.caption(f"{done} / {row['畢業要求']} 學分")

        st.subheader("畢業進度總覽")
        dashboard_df = pd.DataFrame(dashboard_data).reset_index(drop=True)
        st.dataframe(
            dashboard_df,
            use_container_width=True,
            hide_index=True,
        )

        # 額外畢業門檻資訊
        extra_cols = [
            ("通識學分", "通識學分"),
            ("體育(必修不計分)", "體育"),
            ("英語畢業門檻", "英語門檻"),
            ("其他規定", "其他規定"),
        ]
        extra_parts = [
            f"**{label}**：{requirement[col]}"
            for col, label in extra_cols
            if col in requirement.index and pd.notna(requirement[col])
        ]
        if extra_parts:
            st.caption("｜".join(extra_parts))

        # 修課規劃
        st.divider()
        st.header("🗓️ 修課規劃")

        if direction is not None:
            study_plan = generate_study_plan(
                merged_df,
                current_grade,
                direction,
                department=department,
            )

            if study_plan.empty:
                st.success("此方向於目前年級之後的必修與推薦課程皆已完成或修課中！")
            else:
                for grade_key in sorted(study_plan["_年級排序"].unique()):
                    grade_label = GRADE_LABELS.get(grade_key, f"大{grade_key}")
                    st.subheader(grade_label)

                    grade_df = study_plan[study_plan["_年級排序"] == grade_key]

                    sem_col1, sem_col2 = st.columns(2)
                    for sem_col, semester in [(sem_col1, "上"), (sem_col2, "下")]:
                        semester_df = grade_df[grade_df["學期"] == semester]
                        with sem_col:
                            if len(semester_df) == 0:
                                continue
                            st.markdown(f"#### {semester}學期")
                            for _, row in semester_df.iterrows():
                                credit_val = int(row["學分"])
                                tag = row["課程類別"]
                                st.write(f"• {row['課程名稱']}（{credit_val}學分・{tag}）")

                    st.divider()
        else:
            intro_df = pd.DataFrame(dept_cfg["intro_data"])
            st.subheader("方向介紹")
            st.dataframe(
                intro_df,
                use_container_width=True,
                hide_index=True,
            )

            st.caption(f"以下依年級與學期列出四年必修課，以及{grade}起各領域的未修選修課。")
            all_directions = dept_cfg["directions"]

            in_any_direction = pd.Series(False, index=merged_df.index)
            for field in all_directions:
                in_any_direction |= match_direction_series(
                    merged_df["領域"], field, department
                )

            is_required = merged_df["課程類別"].isin(["共同必修", "系定必修"])
            future_electives = (
                (merged_df["狀態"] == "未修")
                & (merged_df["年級排序"] >= current_grade)
                & in_any_direction
            )
            overview_courses = merged_df[is_required | future_electives]

            # 與「已有方向」相同的標題格式：大一 → 上學期／下學期
            for grade_key in sorted(overview_courses["年級排序"].unique()):
                grade_label = GRADE_LABELS.get(grade_key, f"大{grade_key}")
                grade_df = overview_courses[overview_courses["年級排序"] == grade_key]

                st.subheader(grade_label)

                sem_col1, sem_col2 = st.columns(2)
                for sem_col, semester in [(sem_col1, "上"), (sem_col2, "下")]:
                    semester_df = grade_df[grade_df["學期"] == semester]
                    with sem_col:
                        if len(semester_df) == 0:
                            continue
                        st.markdown(f"#### {semester}學期")

                        required_mask = semester_df["課程類別"].isin(["共同必修", "系定必修"])
                        for _, row in semester_df.loc[required_mask].iterrows():
                            st.write(f"• {row['課程名稱']}（{row['學分']:g}學分）")

                        electives = semester_df.loc[~required_mask]
                        for field in all_directions:
                            field_courses = electives[
                                match_direction_series(electives["領域"], field, department)
                            ].sort_values(by=["課程名稱"])

                            if field_courses.empty:
                                continue

                            with st.expander(f"{field} ({len(field_courses)}門)", expanded=False):
                                for _, row in field_courses.iterrows():
                                    st.write(
                                        f"• {row['課程名稱']}（{int(row['學分'])}學分）"
                                    )

                st.divider()


# =========================
# 右側：AI 聊天介面
# =========================

with right_col:
    api_key = load_api_key()

    head_col1, head_col2 = st.columns([3, 1], vertical_alignment="center")
    with head_col1:
        st.subheader("🤖 AI 修課顧問")
    with head_col2:
        if st.button("清除對話", use_container_width=True):
            st.session_state["chat_messages"] = [
                {
                    "role": "assistant",
                    "content": "對話已清除！請問有什麼修課規劃或職涯方向的問題想討論呢？",
                }
            ]
            st.rerun()

    if api_key:
        st.markdown(
            '<span class="ai-header-badge">● Gemini API 已連線（使用 API key.txt）</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<span class="ai-header-badge-warn">● 找不到 API Key，請確認 API key.txt</span>',
            unsafe_allow_html=True,
        )

    with st.expander("⚙️ AI 模型設定", expanded=False):
        selected_model = st.selectbox(
            "選擇 Gemini 模型（忙碌時會自動切換備援模型）",
            AVAILABLE_MODELS,
            index=0,
        )

    # 快捷提問按鈕
    q_col1, q_col2, q_col3 = st.columns(3)
    with q_col1:
        if st.button("📊 畢業還差什麼", use_container_width=True):
            st.session_state["pending_prompt"] = "請根據我目前的資料，幫我整理我離畢業還差哪些學分與門檻？"
    with q_col2:
        if st.button("📅 推薦選課", use_container_width=True):
            st.session_state["pending_prompt"] = "根據我目前的年級與方向，請推薦我接下來最優先修的 5 門課並說明原因。"
    with q_col3:
        if st.button("🧭 職涯建議", use_container_width=True):
            st.session_state["pending_prompt"] = "以我目前科系與方向來看，未來適合哪些職涯發展？建議搭配哪些技能或課程？"

    # 對話訊息區（固定高度可捲動）
    chat_box = st.container(height=520, border=True)
    with chat_box:
        for msg in st.session_state["chat_messages"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    # 聊天輸入框（位於右側欄位底部）
    typed_prompt = st.chat_input(
        "輸入問題，例如：我還差幾學分才能畢業？",
        disabled=not bool(api_key),
    )

    user_prompt = typed_prompt or st.session_state.pop("pending_prompt", None)

    if user_prompt:
        if not api_key:
            st.error("無法讀取 API Key，請確認資料夾內的 `API key.txt` 是否存在且有內容。")
        else:
            st.session_state["chat_messages"].append(
                {"role": "user", "content": user_prompt}
            )
            with chat_box:
                with st.chat_message("user"):
                    st.markdown(user_prompt)

                with st.chat_message("assistant"):
                    with st.spinner("AI 思考中..."):
                        try:
                            if data_loaded:
                                system_prompt = build_student_context(
                                    department=department,
                                    grade=grade,
                                    direction_status=direction_status,
                                    direction=direction,
                                    requirement=requirement,
                                    dashboard_data=dashboard_data,
                                    merged_df=merged_df,
                                    current_grade=current_grade,
                                )
                            else:
                                system_prompt = (
                                    "你是中央大學智慧修課規劃系統的 AI 顧問，請以繁體中文簡潔親切地回答問題。"
                                )

                            reply_text, used_model = ask_gemini(
                                api_key=api_key,
                                preferred_model=selected_model,
                                system_instruction=system_prompt,
                                chat_history=st.session_state["chat_messages"],
                            )
                            if used_model != selected_model:
                                reply_text += f"\n\n*(註：原模型忙碌，已自動切換至 `{used_model}` 回覆)*"

                            st.markdown(reply_text)
                            st.session_state["chat_messages"].append(
                                {"role": "assistant", "content": reply_text}
                            )
                        except Exception as exc:
                            err_reply = f"抱歉，呼叫 Gemini API 時發生錯誤：{exc}"
                            st.error(err_reply)
                            st.session_state["chat_messages"].append(
                                {"role": "assistant", "content": err_reply}
                            )
