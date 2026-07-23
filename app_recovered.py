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
from modules.utils import (
    COMPANY_OPTIONS,
    INTERVIEW_LENGTH_OPTIONS,
    ROLE_OPTIONS,
    analyze_proctoring,
    format_elapsed,
    init_session_state,
    inject_custom_css,
    new_session_id,
    render_progress,
    resolve_company,
    resolve_role,
    save_uploaded_file,
    update_proctor_state,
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
        st.toggle("Enable Proctoring", key="proctoring_enabled")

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
    render_progress("home")
    st.markdown("<div class='hero-title'>Ace Your Next Interview<br>with AI</div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='hero-subtitle'>Upload your resume, configure your target role, "
        "and practice adaptive voice or text interviews powered by "
        "Nemotron AI — with real-time evaluation and personalized coaching.</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div class='stats-bar'>"
        "<div class='stat-item'><span class='stat-value' style='color:#10b981'>✓</span><span class='stat-label'>Resume Parsing</span></div>"
        "<div class='stat-item'><span class='stat-value' style='color:#10b981'>✓</span><span class='stat-label'>Adaptive AI Interview</span></div>"
        "<div class='stat-item'><span class='stat-value' style='color:#10b981'>✓</span><span class='stat-label'>Real-Time Voice Analysis</span></div>"
        "<div class='stat-item'><span class='stat-value' style='color:#10b981'>✓</span><span class='stat-label'>AI Evaluation Report</span></div>"
        "</div>",
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            "<div class='feature-card anim-delay-1'>"
            "<span class='feature-icon'>📄</span>"
            "<div class='feature-step'>Step 1</div>"
            "<div class='feature-title'>Smart Resume Parsing</div>"
            "<div class='feature-desc'>AI extracts skills, education, projects, and experience "
            "from PDF, DOCX, or TXT — building your unique profile.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            "<div class='feature-card anim-delay-2'>"
            "<span class='feature-icon'>🎙️</span>"
            "<div class='feature-step'>Step 2</div>"
            "<div class='feature-title'>Adaptive Interviews</div>"
            "<div class='feature-desc'>AI asks tailored questions with voice or text modes, "
            "adaptive follow-ups, and live proctoring support.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            "<div class='feature-card anim-delay-3'>"
            "<span class='feature-icon'>📊</span>"
            "<div class='feature-step'>Step 3</div>"
            "<div class='feature-title'>Deep Insights</div>"
            "<div class='feature-desc'>Get detailed scores, skill radar charts, "
            "a learning roadmap, and a downloadable PDF report.</div>"
            "</div>",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1.5rem'></div>", unsafe_allow_html=True)
    if st.button("Get Started →", type="primary"):
        st.session_state.step = "upload"
        st.rerun()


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
            st.session_state.resume_data = parse_resume(path)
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

    # Config preview card
    company_display = resolve_company() or "Not set"
    role_display = resolve_role() or "Not set"
    st.markdown(
        f"<div class='config-preview'>"
        f"<div class='config-preview-title'>📋 Interview Configuration</div>"
        f"<div class='config-row'><span class='config-key'>Company</span><span class='config-val'>{company_display}</span></div>"
        f"<div class='config-row'><span class='config-key'>Role</span><span class='config-val'>{role_display}</span></div>"
        f"<div class='config-row'><span class='config-key'>Difficulty</span><span class='config-val'>{st.session_state.difficulty}</span></div>"
        f"<div class='config-row'><span class='config-key'>Questions</span><span class='config-val'>{st.session_state.interview_length}</span></div>"
        f"<div class='config-row'><span class='config-key'>Mode</span><span class='config-val'>{st.session_state.interview_mode}</span></div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    weak_areas: list[str] = []
    previous_answers: list[dict[str, Any]] = []
    for item in st.session_state.question_history:
        previous_answers.append({"question": item["question"], "answer": item["answer"]})
        weak_areas.extend(item.get("evaluation", {}).get("weak_areas", []))

    if st.button("🚀 Generate Interview Questions", type="primary"):
        with st.spinner("Generating adaptive questions..."):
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
    with st.spinner("Generating final summary and roadmap..."):
        try:
            all_weak: list[str] = []
            for evaluation in st.session_state.evaluations:
                all_weak.extend(evaluation.get("weak_areas", []))

            st.session_state.summary_data = build_interview_summary(
                resume_data=st.session_state.resume_data,
                role=st.session_state.role,
                company=st.session_state.company,
                evaluations=st.session_state.evaluations,
                monitoring_metrics=st.session_state.get("monitoring_metrics", {}),
                timeline=st.session_state.get("hr_notes_timeline", []),
            )
            st.session_state.roadmap_data = build_learning_roadmap(
                resume_data=st.session_state.resume_data,
                role=st.session_state.role,
                weak_areas=all_weak,
                evaluations=st.session_state.evaluations,
            )
            st.session_state.interview_complete = True

            supabase = get_supabase_service()
            if supabase.is_configured and st.session_state.session_id:
                try:
                    supabase.complete_session(st.session_state.session_id)
                    st.session_state.supabase_history = supabase.get_interview_history()
                except Exception:
                    pass
        except Exception as exc:
            st.error(f"Final summary failed: {exc}")
            st.session_state.interview_complete = True


import threading
import cv2

@st.cache_resource
def get_video_capture():
    class ProctoringVideoPipeline:
        def __init__(self, src=0):
            self.src = src
            self.frame_lock = threading.Lock()
            self.analysis_lock = threading.Lock()

            self.frame = None
            self.last_good_frame = None
            self.frame_seq = 0
            self.frame_timestamp = 0.0

            self.latest_analysis = None
            self.analysis_seq = -1
            self.analysis_timestamp = 0.0
            self.analysis_latency_ms = 0.0

            self.running = True
            self.cap = None

            self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.analysis_thread = threading.Thread(target=self._analysis_loop, daemon=True)
            self.capture_thread.start()
            self.analysis_thread.start()

        def _open_camera(self):
            """Open the camera and discard warmup frames."""
            cap = cv2.VideoCapture(self.src, cv2.CAP_DSHOW)
            if not cap.isOpened():
                # Fallback: try without explicit backend
                cap = cv2.VideoCapture(self.src)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            # Do NOT set CAP_PROP_BUFFERSIZE — unstable on Windows DSHOW

            # Warmup: discard first 10 frames — Windows cameras always emit
            # garbage/black frames for the first ~300ms after open.
            for _ in range(10):
                cap.read()
                time.sleep(0.03)

            return cap

        def _capture_loop(self):
            """Continuously read frames from camera into the shared frame buffer."""
            self.cap = self._open_camera()
            consecutive_failures = 0

            while self.running:
                if self.cap is None or not self.cap.isOpened():
                    time.sleep(0.5)
                    try:
                        self.cap = self._open_camera()
                        consecutive_failures = 0
                    except Exception:
                        pass
                    continue

                ret, raw_frame = self.cap.read()

                if ret and raw_frame is not None and raw_frame.size > 0:
                    # Make an independent copy immediately — raw_frame is backed
                    # by OpenCV's internal buffer which the next cap.read() will
                    # overwrite in-place.
                    frame = raw_frame.copy()

                    if frame.shape[1] != 640 or frame.shape[0] != 480:
                        frame = cv2.resize(frame, (640, 480))

                    with self.frame_lock:
                        self.frame = frame
                        self.last_good_frame = frame.copy()  # Independent fallback copy
                        self.frame_seq += 1
                        self.frame_timestamp = time.time()

                    consecutive_failures = 0
                else:
                    consecutive_failures += 1
                    time.sleep(0.01)
                    # After 5 seconds of failure, try reopening the camera
                    if consecutive_failures >= 150:
                        print("[Proctor] Camera not responding — attempting reopen...")
                        try:
                            self.cap.release()
                        except Exception:
                            pass
                        time.sleep(1.0)
                        try:
                            self.cap = self._open_camera()
                        except Exception:
                            pass
                        consecutive_failures = 0

        def _analysis_loop(self):
            """Run MediaPipe analysis on captured frames in background."""
            last_processed_seq = -1
            last_started_at = 0.0
            min_interval = 1 / 15  # cap analysis at 15 fps

            while self.running:
                with self.frame_lock:
                    if self.frame is not None:
                        frame = self.frame.copy()
                        frame_seq = self.frame_seq
                    else:
                        frame = None
                        frame_seq = -1

                now = time.time()
                should_skip = (
                    frame is None
                    or frame_seq == last_processed_seq
                    or now - last_started_at < min_interval
                )
                if should_skip:
                    time.sleep(0.005)
                    continue

                last_started_at = now
                started = time.perf_counter()
                try:
                    analysis = analyze_proctoring(frame)
                except Exception as exc:
                    analysis = {
                        "available": False,
                        "face_count": 0,
                        "eye_contact_score": None,
                        "looking_away": False,
                        "status": "Vision Error",
                        "warnings": [f"Vision error: {exc}"],
                        "yaw": 0,
                        "pitch": 0,
                        "roll": 0,
                    }
                analysis["processed_frame_seq"] = frame_seq
                analysis["latency_ms"] = (time.perf_counter() - started) * 1000

                with self.analysis_lock:
                    self.latest_analysis = analysis
                    self.analysis_seq = frame_seq
                    self.analysis_timestamp = time.time()
                    self.analysis_latency_ms = analysis["latency_ms"]
                last_processed_seq = frame_seq

        def read(self):
            """Return latest frame and analysis result (both are independent copies)."""
            with self.frame_lock:
                if self.frame is not None:
                    frame = self.frame.copy()
                    ret = True
                elif self.last_good_frame is not None:
                    frame = self.last_good_frame.copy()
                    ret = True
                else:
                    frame = None
                    ret = False
                frame_seq = self.frame_seq
                frame_age_ms = (time.time() - self.frame_timestamp) * 1000 if self.frame_timestamp else None

            with self.analysis_lock:
                analysis = dict(self.latest_analysis) if self.latest_analysis is not None else None
                analysis_seq = self.analysis_seq
                analysis_age_ms = (time.time() - self.analysis_timestamp) * 1000 if self.analysis_timestamp else None
                analysis_latency_ms = self.analysis_latency_ms

            return ret, frame, analysis, analysis_seq, {
                "frame_seq": frame_seq,
                "frame_age_ms": frame_age_ms,
                "analysis_age_ms": analysis_age_ms,
                "analysis_latency_ms": analysis_latency_ms,
            }

        def stop(self):
            self.running = False
            if self.cap is not None:
                self.cap.release()

    return ProctoringVideoPipeline(0)


@st.fragment(run_every=0.05)
def _live_proctoring_fragment(vid_ph, c1_ph, c2_ph, c3_ph, c4_ph, rot_ph, proc_ph):
    vc = get_video_capture()
    ret, frame, latest_analysis, analysis_seq, perf = vc.read()
    analysis = {
        "face_count": st.session_state.get("face_count", 0),
        "eye_contact_score": st.session_state.get("eye_contact_score"),
        "status": st.session_state.get("proctor_status", "Ready"),
        "warnings": [],
    }
    last_analysis_seq = st.session_state.get("proctor_last_analysis_seq", -1)
    analysis_changed = latest_analysis is not None and analysis_seq != last_analysis_seq
    if analysis_changed:
        analysis = latest_analysis
        update_proctor_state(analysis)
        st.session_state.proctor_last_analysis_seq = analysis_seq
    elif latest_analysis is not None:
        analysis = latest_analysis
    
    if ret and frame is not None:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    else:
        # Fallback: generate a black placeholder frame so the UI never breaks
        import numpy as np
        rgb_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(rgb_frame, "Connecting to webcam...", (120, 240),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (148, 163, 184), 2)

    # Draw status overlay on whichever frame we have
    score = st.session_state.eye_contact_score
    if score is None:
        cv2.putText(rgb_frame, "NO FACE DETECTED", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (239, 68, 68), 2)
    else:
        color = (16, 185, 129) if score >= 80 else ((245, 158, 11) if score >= 40 else (239, 68, 68))
        cv2.putText(rgb_frame, f"Eye Contact: {score:.0f}%", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        if st.session_state.get("multi_face_confirmed", False):
            cv2.putText(rgb_frame, "MULTIPLE FACES", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (239, 68, 68), 2)
        elif "Camera covered or too dark." in analysis.get("warnings", []):
            cv2.putText(rgb_frame, "CAMERA BLOCKED", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (239, 68, 68), 2)

    vid_ph.image(rgb_frame, channels="RGB", use_container_width=True)

    now = time.time()
    last_widget_update = st.session_state.get("proctor_last_widget_update", 0.0)
    if not analysis_changed and now - last_widget_update < 0.1:
        return
    st.session_state.proctor_last_widget_update = now
        
    # 1. Eye Contact
    score = st.session_state.eye_contact_score
    if score is None:
        c1_ph.markdown(f"**🔴 Eye Contact**<br><span style='font-size:1.4rem; color:#94a3b8; font-weight:bold'>--%</span>", unsafe_allow_html=True)
    else:
        eye_icon = "🟢" if score >= 80 else ("🟡" if score >= 40 else "🔴")
        c1_ph.markdown(f"**{eye_icon} Eye Contact**<br><span style='font-size:1.4rem; color:#10b981; font-weight:bold'>{score:.0f}%</span>", unsafe_allow_html=True)
    
    # 2. Look Away
    if st.session_state.look_away_start_time is not None:
        duration = st.session_state.get("look_away_active_duration", 0.0)
        look_icon = "🔴" if duration > 3 else "🟡"
        c2_ph.markdown(f"**{look_icon} Looking Away**<br><span style='font-size:1.4rem; color:#f59e0b; font-weight:bold'>{duration:.1f} sec</span>", unsafe_allow_html=True)
    else:
        c2_ph.markdown(f"**🟢 Looking Away**<br><span style='font-size:1.4rem; color:#94a3b8; font-weight:bold'>0.0 sec</span>", unsafe_allow_html=True)
        
    # 3. Faces
    fc = st.session_state.get("face_count", analysis.get("face_count", 0))
    face_icon = "🟢" if fc == 1 else "🔴"
    c3_ph.markdown(f"**{face_icon} Face Count**<br><span style='font-size:1.4rem; font-weight:bold'>{fc}</span>", unsafe_allow_html=True)
    
    # 4. Events
    mfe = st.session_state.multiple_face_events
    mfe_icon = "🟢" if mfe == 0 else "⚠"
    c4_ph.markdown(f"**{mfe_icon} Multi-Face Events**<br><span style='font-size:1.4rem; font-weight:bold'>{mfe}</span>", unsafe_allow_html=True)
    
    # Head Rotation Status
    rotation = st.session_state.get("head_rotation", {"yaw": 0, "pitch": 0, "roll": 0})
    status = st.session_state.get("proctor_status", analysis.get("status", "Ready"))
    yaw = rotation.get("yaw", 0)
    pitch = rotation.get("pitch", 0)
    roll = rotation.get("roll", 0)
    if fc == 0:
        rot_ph.caption(f"**Status**: {status} | **Head Rotation**: N/A | **Total Look Aways**: {st.session_state.look_away_streak}")
    else:
        rot_status = "Centered"
        if abs(yaw) > 15: rot_status = "Looking Side"
        if pitch > 15: rot_status = "Looking Down"
        if pitch < -10: rot_status = "Looking Up"
        if abs(roll) > 20: rot_status = "Head Tilted"
        rot_ph.caption(f"**Status**: {status} | **Head Rotation**: {rot_status} (Yaw: {yaw:.1f}°, Pitch: {pitch:.1f}°, Roll: {roll:.1f}°) | **Total Look Aways**: {st.session_state.look_away_streak}")
    
    proc_msgs = []
    for warning in st.session_state.proctor_warnings[-3:]:
        proc_msgs.append(f"Proctor: {warning}")
    if perf.get("analysis_latency_ms"):
        proc_msgs.append(f"Vision: {perf['analysis_latency_ms']:.0f} ms")
    proc_ph.caption("<br>".join(proc_msgs) if proc_msgs else "", unsafe_allow_html=True)

def _render_proctoring_panel() -> None:
    if not st.session_state.proctoring_enabled:
        return

    import streamlit.components.v1 as components
    components.html(
        """
        <script>
        document.addEventListener("visibilitychange", () => {
            if(document.hidden) {
                let warning = document.createElement("div");
                warning.style.position = "fixed";
                warning.style.top = "0";
                warning.style.left = "0";
                warning.style.width = "100%";
                warning.style.background = "#ef4444";
                warning.style.color = "white";
                warning.style.padding = "8px";
                warning.style.textAlign = "center";
                warning.style.fontWeight = "bold";
                warning.style.zIndex = "99999";
                warning.innerText = "⚠️ TAB SWITCH DETECTED: This action is recorded.";
                document.body.appendChild(warning);
                setTimeout(() => warning.remove(), 4000);
            }
        });
        </script>
        """,
        height=0,
    )

    st.subheader("Live Interview Proctoring")
    vid_ph = st.empty()
    st.markdown("### Live Analytics Panel")
    col1, col2, col3, col4 = st.columns(4)
    c1_ph = col1.empty()
    c2_ph = col2.empty()
    c3_ph = col3.empty()
    c4_ph = col4.empty()
    rot_ph = st.empty()
    proc_ph = st.empty()

    _live_proctoring_fragment(vid_ph, c1_ph, c2_ph, c3_ph, c4_ph, rot_ph, proc_ph)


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
        f"<div class='speech-bubble'>"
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

    _render_proctoring_panel()

    if st.session_state.show_evaluation and st.session_state.last_evaluation:
        ev = st.session_state.last_evaluation
        overall = ev.get('overall', 0)
        overall_color = 'green' if overall >= 75 else ('amber' if overall >= 50 else 'rose')
        st.markdown(
            f"<div class='metric-card-custom emerald' style='text-align:center; margin-bottom:1rem'>"
            f"<div class='mc-label'>Overall Score</div>"
            f"<div class='mc-value {overall_color}' style='font-size:2.2rem'>{overall:.1f}%</div>"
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
                    metrics = transcribe_audio(st.session_state.pending_audio_bytes, suffix=".webm")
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

    if st.button("📄 Generate PDF Report", type="primary"):
        with st.spinner("Creating PDF report..."):
            try:
                proctoring_data = {
                    "eye_contact": st.session_state.eye_contact_score,
                    "tab_switches": st.session_state.tab_switches,
                    "warnings": st.session_state.proctor_warnings,
                    "monitoring_metrics": st.session_state.get("monitoring_metrics", {}),
                    "multiple_face_events": st.session_state.get("multiple_face_events", 0),
                    "face_count_history": st.session_state.get("face_count_history", []),
                    "head_rotation": st.session_state.get("head_rotation", {}),
                    "proctor_status": st.session_state.get("proctor_status", "Ready"),
                }
                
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
                    proctoring_data=proctoring_data,
                    hr_notes=st.session_state.hr_notes_timeline,
                )
                st.session_state.report_path = report_path

                supabase = get_supabase_service()
                if supabase.is_configured and st.session_state.session_id:
                    try:
                        supabase.save_report(
                            session_id=st.session_state.session_id,
                            report_path=report_path,
                            summary_data=st.session_state.summary_data,
                            roadmap_data=st.session_state.roadmap_data,
                        )
                    except Exception as exc:
                        st.warning(f"Could not save report to Supabase: {exc}")
                st.success("PDF report generated.")
            except Exception as exc:
                st.error(f"Report generation failed: {exc}")

    report_path = st.session_state.get("report_path", "")
    if report_path and os.path.exists(report_path):
        with open(report_path, "rb") as report_file:
            st.download_button(
                label="Download PDF Report",
                data=report_file.read(),
                file_name=os.path.basename(report_path),
                mime="application/pdf",
                type="primary",
            )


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

