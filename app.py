"""HireSense AI - AI Interview Platform."""



from __future__ import annotations



import os

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"  # Prevent OpenMP crash on Windows/Anaconda

import time

from typing import Any



import streamlit as st

from dotenv import load_dotenv



from modules.dashboard import render_full_dashboard

from modules.evaluator import (

    build_interview_summary,

    build_learning_roadmap,

    evaluate_answer,

)

from modules.nemotron_client import get_nemotron_client

from modules.question_generator import generate_follow_up_question, generate_interview_questions

from modules.report_generator import generate_pdf_report

from modules.resume_parser import parse_resume

from modules.speech_to_text import transcribe_audio

from modules.supabase_client import get_supabase_service

from modules.text_to_speech import text_to_speech_file
from modules.companies import get_company_profile
from modules.utils import (

    COMPANY_OPTIONS,

    INTERVIEW_LENGTH_OPTIONS,

    ROLE_OPTIONS,

    format_elapsed,

    init_session_state,

    inject_custom_css,

    new_session_id,

    render_progress,

    resolve_company,

    resolve_role,

    save_uploaded_file,

)



load_dotenv()



try:

    from streamlit_mic_recorder import mic_recorder

except ImportError:

    mic_recorder = None





st.set_page_config(

    page_title="HireSense AI | Intelligent Mock Interview Platform",

    page_icon="🎯",

    layout="wide",

    initial_sidebar_state="expanded",

)



init_session_state()

inject_custom_css()





def check_configuration() -> list[str]:

    errors: list[str] = []

    nemotron = get_nemotron_client()

    if not nemotron.is_configured:

        errors.append(nemotron.configuration_error)



    supabase = get_supabase_service()

    if supabase.is_configured:

        supabase.ensure_schema()

    return errors





def show_config_banner() -> None:

    errors = check_configuration()

    st.session_state.config_errors = errors

    for error in errors:

        if "optional" in error.lower():

            st.info(error)

        elif "missing tables" in error.lower() or "schema" in error.lower():

            st.warning(error)

        else:

            st.error(error)





def sidebar_navigation() -> None:

    with st.sidebar:

        st.markdown(

            "<div class='sidebar-brand'>"

            "<span class='sidebar-brand-icon'>🎯</span>"

            "<div class='sidebar-brand-name'>HireSense AI</div>"

            "<div class='sidebar-brand-tag'>Intelligent Interview Platform</div>"

            "</div>",

            unsafe_allow_html=True,

        )

        st.divider()



        nav_items = {

            "home": ("🏠", "Home"),

            "upload": ("📄", "Upload Resume"),

            "configure": ("⚙️", "Interview Setup"),

            "interview": ("🎙️", "Live Interview"),

            "dashboard": ("📊", "Results Dashboard"),

        }

        for key, (icon, label) in nav_items.items():

            disabled = key == "interview" and not st.session_state.questions

            disabled = disabled or (key == "dashboard" and not st.session_state.evaluations)

            is_active = st.session_state.step == key

            if st.button(

                f"{icon}  {label}" + (" ●" if is_active else ""),

                use_container_width=True,

                disabled=disabled,

                key=f"nav_{key}",

            ):

                st.session_state.step = key

                st.rerun()



        st.divider()

        st.text_input("Your Email (optional)", key="user_email")



        if st.session_state.evaluations:

            from modules.utils import average_scores, best_score



            scores = average_scores(st.session_state.evaluations)

            st.markdown(

                "<div class='sidebar-stats'>"

                "<div class='sidebar-stat-row'>"

                f"<span class='sidebar-stat-label'>Session Avg</span>"

                f"<span class='sidebar-stat-value'>{scores['overall']:.1f}%</span>"

                "</div>"

                "<div class='sidebar-stat-row'>"

                f"<span class='sidebar-stat-label'>Best Score</span>"

                f"<span class='sidebar-stat-value'>{best_score(st.session_state.evaluations):.1f}%</span>"

                "</div>"

                "<div class='sidebar-stat-row'>"

                f"<span class='sidebar-stat-label'>Questions</span>"

                f"<span class='sidebar-stat-value'>{len(st.session_state.evaluations)}</span>"

                "</div>"

                "</div>",

                unsafe_allow_html=True,

            )



        st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

        if st.button("🔄  Reset Session", use_container_width=True):

            for key in list(st.session_state.keys()):

                del st.session_state[key]

            st.rerun()



        st.markdown(

            "<div class='sidebar-footer'>"

            "<div class='sidebar-footer-text'>HireSense AI v2.0 · Powered by Nemotron</div>"

            "</div>",

            unsafe_allow_html=True,

        )





def page_home() -> None:
    # No render_progress on Home page per typical landing pages
    st.markdown("<div style='text-align: center; margin-top: 3rem;'><h1 class='hero-title'>HireSense AI</h1></div>", unsafe_allow_html=True)
    st.markdown(
        "<div style='text-align: center;'><div class='hero-subtitle' style='margin: 0 auto 2rem;'>Your Personal AI Interview Coach<br/>"
        "Practice smarter. Learn faster. Get hired.</div></div>",
        unsafe_allow_html=True,
    )

    # Badges
    st.markdown(
        "<div style='text-align: center; margin-bottom: 3rem;'>"
        "<span class='badge-emerald'>🏢 75+ Company Interview Modes</span>"
        "<span class='badge-indigo'>🎯 Resume-Aware Questions</span>"
        "<span class='badge-amber'>🎤 Voice Interview</span>"
        "<span class='badge-rose'>📊 Personalized Analytics</span>"
        "<span class='badge-emerald'>🤖 Adaptive AI Interviewer</span>"
        "<span class='badge-indigo'>📄 Premium PDF Report</span>"
        "<span class='badge-amber'>🧠 AI Learning Roadmap</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    # Buttons
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("Start Interview 🚀", use_container_width=True, type="primary"):
            st.session_state.step = "upload"
            st.rerun()
    with col2:
        if st.button("Upload Resume 📄", use_container_width=True):
            st.session_state.step = "upload"
            st.rerun()
    with col3:
        if st.button("Explore Companies 🏢", use_container_width=True):
            st.session_state.step = "configure"
            st.rerun()

    st.markdown("<div style='height: 3rem'></div>", unsafe_allow_html=True)

    # Feature Cards
    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        st.markdown(
            "<div class='feature-card anim-delay-1'>"
            "<span class='feature-icon'>📄</span>"
            "<div class='feature-title'>Resume Intelligence</div>"
            "<div class='feature-desc'>AI understands your resume and generates personalized interviews.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div class='feature-card anim-delay-2' style='margin-top:1.5rem'>"
            "<span class='feature-icon'>🎯</span>"
            "<div class='feature-title'>HR Evaluation</div>"
            "<div class='feature-desc'>Receive detailed, recruiter-style feedback on every response.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
    with fc2:
        st.markdown(
            "<div class='feature-card anim-delay-2'>"
            "<span class='feature-icon'>🎙️</span>"
            "<div class='feature-title'>Voice AI Interviews</div>"
            "<div class='feature-desc'>Realistic voice conversations powered by advanced Nemotron AI.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div class='feature-card anim-delay-3' style='margin-top:1.5rem'>"
            "<span class='feature-icon'>🧠</span>"
            "<div class='feature-title'>Learning Roadmap</div>"
            "<div class='feature-desc'>Know exactly what to study next with an AI-generated learning plan.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
    with fc3:
        st.markdown(
            "<div class='feature-card anim-delay-3'>"
            "<span class='feature-icon'>🔄</span>"
            "<div class='feature-title'>Adaptive Follow-up</div>"
            "<div class='feature-desc'>Every answer naturally shapes the direction of the next question.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div class='feature-card anim-delay-4' style='margin-top:1.5rem'>"
            "<span class='feature-icon'>📑</span>"
            "<div class='feature-title'>Premium PDF Report</div>"
            "<div class='feature-desc'>Download a comprehensive, beautiful interview performance report.</div>"
            "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 3rem'></div>", unsafe_allow_html=True)

    # Searchable Companies Section
    st.markdown("<div style='text-align: center;'><h2 class='section-title'>Popular Companies</h2></div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class="company-grid">
            <div class="company-card"><span>Google</span></div>
            <div class="company-card"><span>Microsoft</span></div>
            <div class="company-card"><span>Amazon</span></div>
            <div class="company-card"><span>Mu Sigma</span></div>
            <div class="company-card"><span>Hexaware</span></div>
            <div class="company-card"><span>Nokia</span></div>
            <div class="company-card"><span>Zoho</span></div>
            <div class="company-card"><span>Infosys</span></div>
            <div class="company-card"><span>TCS</span></div>
            <div class="company-card"><span>Accenture</span></div>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.markdown("<div style='height: 3rem'></div>", unsafe_allow_html=True)





def page_upload() -> None:

    render_progress("upload")

    st.markdown(

        "<div class='section-header'>"

        "<div class='section-icon'>📄</div>"

        "<div><div class='section-title'>Upload Your Resume</div>"

        "<div class='section-subtitle'>Upload PDF, DOCX, or TXT — we extract your complete profile</div></div>"

        "</div>",

        unsafe_allow_html=True,

    )



    uploaded = st.file_uploader("Resume", type=["pdf", "docx", "txt"])



    if uploaded and st.button("Parse Resume", type="primary"):

        try:

            path = save_uploaded_file(uploaded)

            st.session_state.resume_path = path

            parsed = parse_resume(path)

            # STEP 6: Confirm what we're writing to session_state
            print("[APP-DEBUG] Writing resume_data to session_state:")
            for k, v in parsed.items():
                if k != "raw_text":
                    print(f"  {k}: {v!r}")

            st.session_state.resume_data = parsed

            # Clear stale downstream state from a previous session
            for stale_key in ("pdf_generation_started", "report_path", "questions",
                              "evaluations", "summary_data", "roadmap_data",
                              "interview_complete", "session_id"):
                if stale_key in st.session_state:
                    del st.session_state[stale_key]

            st.success("✅ Resume parsed successfully.")

        except Exception as exc:

            st.error(f"Resume parsing failed: {exc}")



    data = st.session_state.resume_data

    if data:

        name = data.get("name", "Unknown")

        skills = data.get("skills", [])

        technologies = data.get("technologies", [])

        skills_html = " ".join(f"<span class='badge-emerald'>{s}</span>" for s in skills) if skills else "<span style='color:#64748b'>No skills detected</span>"

        tech_html = " ".join(f"<span class='badge-indigo'>{t}</span>" for t in technologies) if technologies else "<span style='color:#64748b'>No technologies detected</span>"



        st.markdown(

            f"<div class='profile-card'>"

            f"<div class='profile-name'>👤 {name}</div>"

            f"<div class='profile-section-title'>Skills</div>"

            f"<div>{skills_html}</div>"

            f"<div class='profile-section-title'>Technologies</div>"

            f"<div>{tech_html}</div>"

            f"</div>",

            unsafe_allow_html=True,

        )



        col1, col2, col3 = st.columns(3)

        with col1:

            st.markdown(

                "<div class='section-header'><div class='section-icon'>🎓</div>"

                "<div class='section-title' style='font-size:1rem'>Education</div></div>",

                unsafe_allow_html=True,

            )

            for item in data.get("education", []):

                st.markdown(f"<div class='mini-card'>🎓 {item}</div>", unsafe_allow_html=True)

            if not data.get("education"):

                st.caption("No education entries detected.")

        with col2:

            st.markdown(

                "<div class='section-header'><div class='section-icon'>🚀</div>"

                "<div class='section-title' style='font-size:1rem'>Projects</div></div>",

                unsafe_allow_html=True,

            )

            for item in data.get("projects", []):

                st.markdown(f"<div class='mini-card'>🚀 {item}</div>", unsafe_allow_html=True)

            if not data.get("projects"):

                st.caption("No project entries detected.")

        with col3:

            st.markdown(

                "<div class='section-header'><div class='section-icon'>💼</div>"

                "<div class='section-title' style='font-size:1rem'>Experience</div></div>",

                unsafe_allow_html=True,

            )

            for item in data.get("experience", []):

                st.markdown(f"<div class='mini-card'>💼 {item}</div>", unsafe_allow_html=True)

            if not data.get("experience"):

                st.caption("No experience entries detected.")



        st.markdown("<div style='height: 1rem'></div>", unsafe_allow_html=True)

        if st.button("Continue to Setup →", type="primary"):

            st.session_state.step = "configure"

            st.rerun()





def _persist_session_start() -> None:

    supabase = get_supabase_service()

    if not supabase.is_configured:

        return

    try:

        ok, _ = supabase.ensure_schema()

        if not ok:

            return

        user = None

        if st.session_state.user_email:

            user = supabase.upsert_user(st.session_state.user_email)

        resume_row = supabase.save_resume(

            user_id=user.get("id") if user else None,

            file_path=st.session_state.resume_path,

            parsed_data=st.session_state.resume_data,

        )

        session_row = supabase.create_interview_session(

            user_id=user.get("id") if user else None,

            resume_id=resume_row.get("id") if resume_row else None,

            company=st.session_state.company,

            role=st.session_state.role,

            difficulty=st.session_state.difficulty,

            interview_mode=st.session_state.interview_mode,

            question_count=len(st.session_state.questions),

        )

        if session_row:

            st.session_state.session_id = session_row.get("id", st.session_state.session_id)

    except Exception as exc:

        print(f"[Supabase Debug] Persistence warning ignored for UI: {exc}")





def page_configure() -> None:

    render_progress("configure")

    st.markdown(

        "<div class='section-header'>"

        "<div class='section-icon'>⚙️</div>"

        "<div><div class='section-title'>Interview Setup</div>"

        "<div class='section-subtitle'>Configure your target company, role, and preferences</div></div>"

        "</div>",

        unsafe_allow_html=True,

    )



    if not st.session_state.resume_data:

        st.warning("Please upload and parse a resume first.")

        if st.button("Go to Upload"):

            st.session_state.step = "upload"

            st.rerun()

        return



    col1, col2 = st.columns(2)

    with col1:

        st.session_state.company_choice = st.selectbox(

            "Target Company",

            COMPANY_OPTIONS,

            index=COMPANY_OPTIONS.index(st.session_state.company_choice)

            if st.session_state.company_choice in COMPANY_OPTIONS

            else 0,

        )

        if st.session_state.company_choice == "Custom":

            st.session_state.custom_company = st.text_input(

                "Custom Company Name",

                value=st.session_state.custom_company,

            )

        st.session_state.company = resolve_company()



        st.session_state.role_choice = st.selectbox(

            "Target Role",

            ROLE_OPTIONS,

            index=ROLE_OPTIONS.index(st.session_state.role_choice)

            if st.session_state.role_choice in ROLE_OPTIONS

            else 0,

        )

        if st.session_state.role_choice == "Custom":

            st.session_state.custom_role = st.text_input(

                "Custom Role Title",

                value=st.session_state.custom_role,

            )

        st.session_state.role = resolve_role()



    with col2:

        st.session_state.difficulty = st.selectbox(

            "Difficulty",

            ["Easy", "Medium", "Hard"],

            index=["Easy", "Medium", "Hard"].index(st.session_state.difficulty),

        )

        length_label = st.selectbox(

            "Interview Length",

            list(INTERVIEW_LENGTH_OPTIONS.keys()),

            index=list(INTERVIEW_LENGTH_OPTIONS.values()).index(st.session_state.interview_length)

            if st.session_state.interview_length in INTERVIEW_LENGTH_OPTIONS.values()

            else 1,

        )

        st.session_state.interview_length = INTERVIEW_LENGTH_OPTIONS[length_label]

        st.session_state.interview_mode = st.radio(

            "Interview Mode",

            ["Voice", "Text"],

            index=0 if st.session_state.interview_mode == "Voice" else 1,

            horizontal=True,

        )



    nemotron = get_nemotron_client()

    if not nemotron.is_configured:

        st.error(nemotron.configuration_error)

        return



    company_display = resolve_company() or "Not set"
    role_display = resolve_role() or "Not set"
    
    company_profile = get_company_profile(company_display)
    
    st.markdown(
        f"<div class='config-preview'>"
        f"<div class='config-preview-title'>📋 Interview Configuration</div>"
        f"<div class='config-row'><span class='config-key'>Company</span><span class='config-val'>{company_profile.get('name', company_display)}</span></div>"
        f"<div class='config-row'><span class='config-key'>Industry</span><span class='config-val'>{company_profile.get('industry', 'N/A')}</span></div>"
        f"<div class='config-row'><span class='config-key'>Role</span><span class='config-val'>{role_display}</span></div>"
        f"<div class='config-row'><span class='config-key'>Difficulty</span><span class='config-val'>{st.session_state.difficulty}</span></div>"
        f"<div class='config-row'><span class='config-key'>Questions</span><span class='config-val'>{st.session_state.interview_length}</span></div>"
        f"<div class='config-row'><span class='config-key'>Mode</span><span class='config-val'>{st.session_state.interview_mode}</span></div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    if "description" in company_profile:
        st.info(f"**{company_profile['name']} Profile:** {company_profile['description']}")



    weak_areas: list[str] = []

    previous_answers: list[dict[str, Any]] = []

    for item in st.session_state.question_history:

        previous_answers.append({"question": item["question"], "answer": item["answer"]})

        weak_areas.extend(item.get("evaluation", {}).get("weak_areas", []))



    if st.button("🚀 Generate Interview Questions", type="primary"):
        st.markdown(
            "<div class='typing-indicator'>"
            "<div class='typing-dot'></div><div class='typing-dot'></div><div class='typing-dot'></div>"
            "<span style='color:#10b981; font-weight:600; margin-left:8px'>AI is preparing questions...</span>"
            "</div>",
            unsafe_allow_html=True
        )
        with st.spinner(""):

            try:

                print("=" * 80)

                print("RESUME DATA:")

                print(st.session_state.resume_data)

                print("COMPANY:", st.session_state.company)

                print("ROLE:", st.session_state.role)

                print("DIFFICULTY:", st.session_state.difficulty)

                print("=" * 80)

                questions = generate_interview_questions(

                    resume_data=st.session_state.resume_data,

                    company=st.session_state.company,

                    role=st.session_state.role,

                    difficulty=st.session_state.difficulty,

                    count=st.session_state.interview_length,

                    previous_answers=previous_answers or None,

                    weak_areas=weak_areas or None,

                )

                st.session_state.questions = questions

                st.session_state.current_question_index = 0

                st.session_state.answers = []

                st.session_state.evaluations = []

                st.session_state.question_history = []

                st.session_state.interview_complete = False

                st.session_state.follow_up_pending = False

                st.session_state.answer_submitted = False

                st.session_state.show_evaluation = False

                st.session_state.session_id = new_session_id()

                _persist_session_start()

                st.success("✅ Interview ready — questions generated!")

            except Exception as exc:

                st.error(f"Question generation failed: {exc}")



    if st.session_state.questions:

        st.markdown(

            "<div class='section-header' style='margin-top:1rem'>"

            "<div class='section-icon'>📝</div>"

            "<div class='section-title'>Generated Questions</div>"

            "</div>",

            unsafe_allow_html=True,

        )

        for index, question in enumerate(st.session_state.questions, start=1):

            st.markdown(

                f"<div class='mini-card'><strong style='color:#10b981'>Q{index}.</strong> {question}</div>",

                unsafe_allow_html=True,

            )



        if st.button("Start Interview →", type="primary"):

            st.session_state.step = "interview"

            st.session_state.interview_started_at = time.time()

            st.session_state.question_started_at = time.time()

            st.session_state.answer_submitted = False

            st.session_state.show_evaluation = False

            st.rerun()





def _current_question_text() -> str:

    if st.session_state.follow_up_pending and st.session_state.current_follow_up:

        return st.session_state.current_follow_up

    index = st.session_state.current_question_index

    questions = st.session_state.questions

    if 0 <= index < len(questions):

        return questions[index]

    return ""





def _save_to_supabase(question: str, answer: str, transcript: str, evaluation: dict[str, Any]) -> None:

    supabase = get_supabase_service()

    session_id = st.session_state.session_id

    if not supabase.is_configured or not session_id:

        return

    try:

        ok, _ = supabase.ensure_schema()

        if not ok:

            return

        question_row = supabase.save_question(

            session_id=session_id,

            question_text=question,

            question_order=len(st.session_state.question_history) + 1,

            is_follow_up=st.session_state.follow_up_pending,

        )

        if question_row:

            answer_row = supabase.save_answer(

                question_id=question_row["id"],

                answer_text=answer,

                transcript=transcript,

                input_mode=st.session_state.interview_mode.lower(),

            )

            if answer_row:

                supabase.save_score(answer_row["id"], evaluation)

    except Exception as exc:

        st.warning(f"Could not save to Supabase: {exc}")





def _finalize_interview() -> None:

    with st.status("📊 Analyzing interview data...", expanded=True) as status:
        st.write("Evaluating performance...")

        try:

            all_weak: list[str] = []

            for evaluation in st.session_state.evaluations:

                all_weak.extend(evaluation.get("weak_areas", []))



            import concurrent.futures
            
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                future_summary = executor.submit(
                    build_interview_summary,
                    resume_data=st.session_state.resume_data,
                    role=st.session_state.role,
                    company=st.session_state.company,
                    evaluations=st.session_state.evaluations,
                    monitoring_metrics=st.session_state.get("monitoring_metrics", {}),
                    timeline=st.session_state.get("hr_notes_timeline", []),
                )
                
                future_roadmap = executor.submit(
                    build_learning_roadmap,
                    resume_data=st.session_state.resume_data,
                    role=st.session_state.role,
                    weak_areas=all_weak,
                    evaluations=st.session_state.evaluations,
                )

                st.session_state.summary_data = future_summary.result()
                st.session_state.roadmap_data = future_roadmap.result()

            st.session_state.interview_complete = True



            supabase = get_supabase_service()

            if supabase.is_configured and st.session_state.session_id:

                try:

                    supabase.complete_session(st.session_state.session_id)

                    st.session_state.supabase_history = supabase.get_interview_history()

                except Exception:

                    pass
                
            status.update(label="Dashboard ready!", state="complete")

        except Exception as exc:

            st.error(f"Final summary failed: {exc}")

            st.session_state.interview_complete = True

def page_interview() -> None:

    render_progress("interview")

    st.markdown(

        "<div class='section-header'>"

        "<div class='section-icon'>🎙️</div>"

        "<div><div class='section-title'>Live Interview</div>"

        "<div class='section-subtitle'>Answer each question thoughtfully — AI evaluates in real-time</div></div>"

        "</div>",

        unsafe_allow_html=True,

    )



    if not st.session_state.questions:

        st.warning("Generate interview questions first.")

        if st.button("Go to Setup"):

            st.session_state.step = "configure"

            st.rerun()

        return



    total = len(st.session_state.questions)

    current_index = st.session_state.current_question_index



    if st.session_state.interview_started_at:

        elapsed = time.time() - st.session_state.interview_started_at

        q_elapsed = time.time() - st.session_state.question_started_at

        tcol1, tcol2, tcol3 = st.columns(3)

        with tcol1:

            st.markdown(

                f"<div class='timer-card'>"

                f"<div class='timer-label'>⏱️ Interview</div>"

                f"<div class='timer-value'>{format_elapsed(elapsed)}</div>"

                f"</div>",

                unsafe_allow_html=True,

            )

        with tcol2:

            st.markdown(

                f"<div class='timer-card'>"

                f"<div class='timer-label'>⏳ Question</div>"

                f"<div class='timer-value'>{format_elapsed(q_elapsed)}</div>"

                f"</div>",

                unsafe_allow_html=True,

            )

        with tcol3:

            st.markdown(

                f"<div class='timer-card'>"

                f"<div class='timer-label'>📋 Progress</div>"

                f"<div class='timer-value'>{min(current_index + 1, total)}/{total}</div>"

                f"</div>",

                unsafe_allow_html=True,

            )



    interview_progress = min(current_index / max(total, 1), 1.0)

    if st.session_state.follow_up_pending:

        interview_progress = min((current_index + 0.5) / max(total, 1), 1.0)

    st.progress(interview_progress, text=f"Interview progress: {int(interview_progress * 100)}%")



    question = _current_question_text()

    if not question and not st.session_state.interview_complete:

        _finalize_interview()

        st.session_state.step = "dashboard"

        st.rerun()

        return



    if st.session_state.follow_up_pending:

        q_label = "🔄 Adaptive Follow-Up"

    else:

        q_label = f"Question {min(current_index + 1, total)} of {total}"



    st.markdown(
        f"<div class='speech-bubble slide-in-right'>"

        f"<span class='bubble-label'>{q_label}</span>"

        f"<div class='bubble-text'>{question}</div>"

        f"</div>",

        unsafe_allow_html=True,

    )



    if st.session_state.interview_mode == "Voice":

        if question != st.session_state.get("last_spoken_question", ""):

            try:

                audio_path = text_to_speech_file(question)

                st.session_state.last_audio_path = audio_path

                st.session_state.last_spoken_question = question

                st.audio(audio_path, format="audio/mp3", autoplay=True)

            except Exception as exc:

                st.warning(f"TTS unavailable: {exc}")

        elif st.session_state.last_audio_path:

            st.audio(st.session_state.last_audio_path, format="audio/mp3")



    if st.session_state.show_evaluation and st.session_state.last_evaluation:

        ev = st.session_state.last_evaluation

        overall = ev.get('overall', 0)

        overall_color = 'green' if overall >= 75 else ('amber' if overall >= 50 else 'rose')

        st.markdown(
            f"<div style='position:relative'>"
            f"<div class='score-popup'>+{overall:.0f} Score</div>"
            f"<div class='metric-card-custom emerald' style='text-align:center; margin-bottom:1rem'>"

            f"<div class='mc-label'>Overall Score</div>"

            f"<div class='mc-value {overall_color}' style='font-size:2.2rem'>{overall:.1f}%</div>"
            f"</div>"
            f"</div>",

            unsafe_allow_html=True,

        )

        mcols = st.columns(4)

        ev_items = [

            ("💬", "Communication", ev.get('communication', 0), "emerald"),

            ("🧠", "Understanding", ev.get('understanding', 0), "indigo"),

            ("⚡", "Logic", ev.get('logic', 0), "amber"),

            ("👑", "Ownership", ev.get('ownership', 0), "emerald"),

        ]

        for col, (icon, label, val, color) in zip(mcols, ev_items):

            with col:

                st.markdown(

                    f"<div class='metric-card-custom {color}'>"

                    f"<span class='mc-icon'>{icon}</span>"

                    f"<div class='mc-label'>{label}</div>"

                    f"<div class='mc-value'>{val:.1f}%</div>"

                    f"</div>",

                    unsafe_allow_html=True,

                )

        feedback = ev.get('feedback', '')

        if feedback:

            st.markdown(

                f"<div class='card' style='margin-top:1rem'>"

                f"<div style='color:#10b981; font-size:0.72rem; font-weight:700; text-transform:uppercase; letter-spacing:0.1em; margin-bottom:0.5rem'>💡 Feedback</div>"

                f"<div style='color:#cbd5e1; line-height:1.7'>{feedback}</div>"

                f"</div>",

                unsafe_allow_html=True,

            )



        if st.button("Next Question →", type="primary"):

            st.session_state.show_evaluation = False

            st.session_state.answer_submitted = False

            st.session_state.transcript = ""

            st.session_state.question_started_at = time.time()



            if st.session_state.follow_up_pending:

                st.session_state.follow_up_pending = False

                st.session_state.current_follow_up = ""

                st.session_state.current_question_index += 1

            elif st.session_state.get("_pending_follow_up"):

                st.session_state.follow_up_pending = True

                st.session_state.current_follow_up = st.session_state.pop("_pending_follow_up")

            else:

                st.session_state.current_question_index += 1



            if st.session_state.current_question_index >= total and not st.session_state.follow_up_pending:

                _finalize_interview()

                st.session_state.step = "dashboard"

            st.rerun()

        return



    answer_text = ""

    transcript = ""



    if st.session_state.interview_mode == "Voice":
        st.subheader("Record Your Answer")
        st.markdown(
            "<div class='voice-waveform'>"
            "<div class='waveform-bar'></div><div class='waveform-bar'></div><div class='waveform-bar'></div><div class='waveform-bar'></div><div class='waveform-bar'></div>"
            "</div>", unsafe_allow_html=True
        )

        if mic_recorder is None:

            st.error("streamlit-mic-recorder is not installed.")

        else:

            audio = mic_recorder(

                start_prompt="🎤 Start Recording",

                stop_prompt="⏹ Stop Recording",

                format="webm",

                key=f"mic_recorder_{current_index}_{st.session_state.follow_up_pending}",

            )

            

            # When audio is returned, save it to session state and trigger rerun to unblock UI

            if audio and audio.get("bytes"):

                if st.session_state.get("last_processed_audio") != audio["bytes"]:

                    audio_bytes = audio["bytes"]

                    print(f"[1] Stop Recording clicked. Audio captured ({len(audio_bytes)} bytes).")

                    print(f"[1a] Audio header bytes: {audio_bytes[:16]}")

                    st.session_state.last_processed_audio = audio_bytes

                    st.session_state.pending_audio_bytes = audio_bytes

                    st.rerun()



        # If we have pending audio that hasn't been transcribed yet

        if getattr(st.session_state, "pending_audio_bytes", None):

            with st.spinner("Transcribing audio (20s timeout)..."):

                try:
                    resume_data = st.session_state.get("resume_data", {})
                    candidate_name = resume_data.get("name", "")
                    skills_list = resume_data.get("skills", [])
                    skills_str = ", ".join(skills_list) if isinstance(skills_list, list) else str(skills_list)
                    role = st.session_state.get("role", "")
                    company = st.session_state.get("company", "")
                    prompt_str = f"Interview for {role} at {company}. Candidate: {candidate_name}. Skills: {skills_str}."
                    
                    metrics = transcribe_audio(st.session_state.pending_audio_bytes, suffix=".webm", initial_prompt=prompt_str)
                    st.session_state.transcript = metrics.get("transcript", "")

                    st.session_state.transcription_metrics = metrics

                    print(f"[11] Saving transcript to session_state")

                    # Clear pending audio so we don't re-transcribe on next rerun

                    st.session_state.pending_audio_bytes = None

                    st.rerun()

                except Exception as exc:

                    import traceback

                    st.error(f"Unable to transcribe audio: {exc}")

                    print(f"[ERROR] app.py caught transcription failure: {exc}")

                    traceback.print_exc()

                    st.session_state.pending_audio_bytes = None



        if st.session_state.transcript:

            print("[12] Rendering transcript textbox")

            metrics = st.session_state.get("transcription_metrics", {})

            if metrics:

                st.markdown(

                    "<div style='display:flex; gap:10px; margin-bottom:10px; font-size:0.85rem;'>"

                    f"<div class='badge-emerald'>Confidence: {metrics.get('confidence', 0)}%</div>"

                    f"<div class='badge-indigo'>Duration: {metrics.get('duration', 0)}s</div>"

                    f"<div class='badge-amber'>Words: {metrics.get('words_detected', 0)}</div>"

                    f"<div class='badge-rose'>Speed: {metrics.get('speaking_speed', 0)} WPM</div>"

                    "</div>",

                    unsafe_allow_html=True

                )

            

            answer_text = st.text_area(

                "Transcript (review and edit before evaluation)",

                value=st.session_state.transcript,

                height=120,

                key=f"transcript_editor_{current_index}",

            )

    else:

        answer_text = st.text_area(

            "Type your answer",

            height=180,

            key=f"text_answer_{current_index}_{st.session_state.follow_up_pending}",

        )



    col1, col2, col3 = st.columns(3)

    with col1:

        submit = st.button("Submit Answer", type="primary")

    with col2:

        skip = st.button("Skip to Results")

    with col3:

        st.button("← Previous", disabled=True, help="Previous question navigation is disabled during live interview.")



    if skip:

        _finalize_interview()

        st.session_state.step = "dashboard"

        st.rerun()



    if submit:

        final_answer = answer_text.strip() if isinstance(answer_text, str) else ""

        if not final_answer:

            st.warning("Please provide an answer before submitting.")

            return



        print("[Debug] Evaluation starting...")

        with st.spinner("Evaluating your answer..."):

            try:

                evaluation = evaluate_answer(

                    question=question,

                    answer=final_answer,

                    resume_data=st.session_state.resume_data,

                    role=st.session_state.role,

                )

                print("[Debug] Evaluation finished.")

            except Exception as exc:

                print(f"[Debug] Evaluation failed: {exc}")

                st.error(f"Evaluation failed: {exc}")

                return



        st.session_state.evaluations.append(evaluation)

        st.session_state.answers.append(final_answer)

        

        if evaluation.get("hr_notes"):

            st.session_state.hr_notes_timeline.append({

                "question": question,

                "notes": evaluation["hr_notes"]

            })

            

        history_item = {

            "question": question,

            "answer": final_answer,

            "transcript": transcript or final_answer,

            "evaluation": evaluation,

        }

        st.session_state.question_history.append(history_item)

        st.session_state.last_evaluation = evaluation

        st.session_state.show_evaluation = True

        st.session_state.answer_submitted = True

        

        print("[Debug] Supabase insert started...")

        _save_to_supabase(question, final_answer, transcript or final_answer, evaluation)

        print("[Debug] Supabase insert success (or fallback handled).")



        needs_follow_up = (

            not st.session_state.follow_up_pending

            and evaluation.get("overall", 0) < 75

            and current_index < total

        )

        if needs_follow_up:

            try:

                follow_up = generate_follow_up_question(

                    question=question,

                    answer=final_answer,

                    evaluation=evaluation,

                    role=st.session_state.role,

                )

                st.session_state["_pending_follow_up"] = follow_up

            except Exception as exc:

                st.warning(f"Follow-up generation skipped: {exc}")



        st.rerun()



    if st.session_state.question_history:

        st.divider()

        st.subheader("Question History")

        for index, item in enumerate(reversed(st.session_state.question_history), start=1):

            qnum = len(st.session_state.question_history) - index + 1

            evaluation = item.get("evaluation", {})

            with st.expander(f"Q{qnum} — Score: {evaluation.get('overall', 0):.1f}%"):

                st.markdown(f"**Question:** {item['question']}")

                st.markdown(f"**Answer:** {item['answer']}")





def page_dashboard() -> None:

    render_progress("dashboard")

    st.markdown(

        "<div class='section-header'>"

        "<div class='section-icon'>📊</div>"

        "<div><div class='section-title'>Interview Results Dashboard</div>"

        "<div class='section-subtitle'>Comprehensive analysis of your interview performance</div></div>"

        "</div>",

        unsafe_allow_html=True,

    )



    if not st.session_state.evaluations:

        st.warning("Complete at least one interview question to view results.")

        return



    history = st.session_state.supabase_history

    if not history:

        supabase = get_supabase_service()

        if supabase.is_configured:

            try:

                ok, _ = supabase.ensure_schema()

                if ok:

                    history = supabase.get_interview_history()

                    st.session_state.supabase_history = history

            except Exception:

                history = []



    render_full_dashboard(

        evaluations=st.session_state.evaluations,

        summary_data=st.session_state.summary_data,

        roadmap_data=st.session_state.roadmap_data,

        history=history,

    )



    if not st.session_state.get("pdf_generation_started"):
        st.session_state.pdf_generation_started = True
        
        import threading
        from streamlit.runtime.scriptrunner import add_script_run_ctx
        
        def _generate_pdf_background():
            try:
                report_path = generate_pdf_report(
                    candidate_name=st.session_state.resume_data.get("name", "Candidate"),
                    company=st.session_state.company,
                    role=st.session_state.role,
                    difficulty=st.session_state.difficulty,
                    interview_mode=st.session_state.interview_mode,
                    question_history=st.session_state.question_history,
                    evaluations=st.session_state.evaluations,
                    summary_data=st.session_state.summary_data,
                    roadmap_data=st.session_state.roadmap_data,
                    hr_notes=st.session_state.hr_notes_timeline,
                )
                
                supabase = get_supabase_service()
                if supabase.is_configured and st.session_state.session_id:
                    try:
                        supabase.save_report(
                            session_id=st.session_state.session_id,
                            report_path=report_path,
                            summary_data=st.session_state.summary_data,
                            roadmap_data=st.session_state.roadmap_data,
                        )
                    except Exception:
                        pass
                
                st.session_state.report_path = report_path
            except Exception as exc:
                print(f"Background PDF generation failed: {exc}")
                
        t = threading.Thread(target=_generate_pdf_background)
        add_script_run_ctx(t)
        t.start()

    @st.fragment(run_every=2)
    def _pdf_download_fragment():
        report_path = st.session_state.get("report_path", "")
        if report_path and os.path.exists(report_path):
            with open(report_path, "rb") as report_file:
                st.download_button(
                    label="📄 Download PDF Report",
                    data=report_file.read(),
                    file_name=os.path.basename(report_path),
                    mime="application/pdf",
                    type="primary",
                )
        else:
            st.caption("⏳ Generating PDF in background...")

    _pdf_download_fragment()




def main() -> None:

    sidebar_navigation()

    show_config_banner()



    step = st.session_state.step

    if step == "home":

        page_home()

    elif step == "upload":

        page_upload()

    elif step == "configure":

        page_configure()

    elif step == "interview":

        page_interview()

    elif step == "dashboard":

        page_dashboard()

    else:

        st.session_state.step = "home"

        page_home()





if __name__ == "__main__":

    main()


