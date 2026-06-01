import streamlit as st
import sqlite3
import bcrypt
import json
import os
import time

from pypdf import PdfReader
from resume_analyzer import analyze_resume_jd
from interview_engine import generate_questions, evaluate_interview
from streamlit_mic_recorder import mic_recorder

# Disable unnecessary warning flags
os.environ["TRANSFORMERS_NO_TORCHVISION"] = "1"

# ---------------- NATIVE BROWSER SPEAK ENGINE ----------------
def browser_speak(text):
    """Triggers the client browser to speak out loud using standard Web Speech API"""
    clean_text = text.replace('"', '\\"').replace('\n', ' ')
    html_code = f"""
    <script>
        if ('speechSynthesis' in window) {{
            window.speechSynthesis.cancel();
            var msg = new SpeechSynthesisUtterance("{clean_text}");
            window.speechSynthesis.speak(msg);
        }}
    </script>
    """
    st.components.v1.html(html_code, height=0, width=0)

# ---------------- DATABASE CONNECTION ----------------
conn = sqlite3.connect("users.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS analysis_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    resume_score REAL,
    matched_skills TEXT,
    missing_skills TEXT,
    strong_areas TEXT,
    weak_areas TEXT,
    candidate_level TEXT,
    recommended_start_difficulty TEXT
)
""")
conn.commit()

# ---------------- PDF TEXT EXTRACTION ----------------
def extract_text(pdf_file):
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

# ---------------- AUTH MECHANISMS ----------------
def create_user(name, email, password):
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    try:
        cursor.execute("INSERT INTO users VALUES (NULL,?,?,?)", (name, email, hashed))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(email, password):
    cursor.execute("SELECT * FROM users WHERE email=?", (email,))
    user = cursor.fetchone()
    if user and bcrypt.checkpw(password.encode(), user[3]):
        return user
    return None

def save_result(user_id, result):
    cursor.execute("""
        INSERT INTO analysis_results VALUES (NULL,?,?,?,?,?,?,?,?)
    """, (
        user_id,
        result["resume_score"],
        json.dumps(result.get("matched_skills", [])),
        json.dumps(result.get("missing_skills", [])),
        json.dumps(result.get("strong_areas", [])),
        json.dumps(result.get("weak_areas", [])),
        result.get("candidate_level", "Beginner"),
        result.get("recommended_start_difficulty", "Easy")
    ))
    conn.commit()

# ---------------- INITIALIZE SESSION STATES ----------------
if "logged_in" not in st.session_state: st.session_state.logged_in = False
if "user_id" not in st.session_state: st.session_state.user_id = None
if "name" not in st.session_state: st.session_state.name = ""

if "interview_started" not in st.session_state: st.session_state.interview_started = False
if "questions" not in st.session_state: st.session_state.questions = []
if "q_index" not in st.session_state: st.session_state.q_index = 0
if "answers" not in st.session_state: st.session_state.answers = []
if "phase" not in st.session_state: st.session_state.phase = "idle"   
if "start_time" not in st.session_state: st.session_state.start_time = None
if "current_transcript" not in st.session_state: st.session_state.current_transcript = ""
if "last_spoken_idx" not in st.session_state: st.session_state.last_spoken_idx = -1
if "jd_text_context" not in st.session_state: st.session_state.jd_text_context = ""

# ---------------- UI CONFIGURATION ----------------
st.set_page_config(page_title="Hack2Hire", page_icon="🤖")
st.title("🤖 AI Interview System")

# ================= DASHBOARD ROUTING =================
if st.session_state.logged_in:
    st.success(f"Welcome {st.session_state.name}")

    if not st.session_state.interview_started:
        st.subheader("Upload Resume & JD")
        resume_file = st.file_uploader("Resume PDF", type=["pdf"], key="r1")
        jd_file = st.file_uploader("JD PDF", type=["pdf"], key="j1")

        if st.button("Run Analysis"):
            if resume_file and jd_file:
                resume_text = extract_text(resume_file)
                st.session_state.jd_text_context = extract_text(jd_file)

                # Call your local analyzer file
                result = analyze_resume_jd(resume_text, st.session_state.jd_text_context)
                save_result(st.session_state.user_id, result)

                st.success("Analysis Done")
                st.write(result)

        # -------- START INTERVIEW BUTTON --------
        if st.button("🎤 Start Interview"):
            # Call your local engine question generator directly
            st.session_state.questions = generate_questions(st.session_state.jd_text_context)
            st.session_state.q_index = 0
            st.session_state.answers = []
            st.session_state.interview_started = True
            st.session_state.phase = "thinking"
            st.session_state.start_time = time.time()
            st.session_state.current_transcript = ""
            st.session_state.last_spoken_idx = -1
            st.rerun()

    # ================= RUNNING INTERVIEW SYSTEM =================
    if st.session_state.interview_started:
        idx = st.session_state.q_index
        questions = st.session_state.questions

        if idx < len(questions):
            q = questions[idx]
            st.subheader(f"Question {idx+1}/{len(questions)}")
            
            # Text-To-Speech audio delivery inside browser
            if st.session_state.last_spoken_idx != idx:
                browser_speak(q)
                st.session_state.last_spoken_idx = idx

            # ---------------- THINKING PHASE ----------------
            if st.session_state.phase == "thinking":
                remaining = 25 - int(time.time() - st.session_state.start_time)
                st.info("🧠 Think before answering")
                st.warning(f"Time left: {max(0, remaining)}s")
                st.write("🎧 Question:")
                st.write(q)

                time.sleep(1)
                if remaining <= 0:
                    st.session_state.phase = "speaking"
                    st.session_state.start_time = time.time()
                st.rerun()

            # ---------------- SPEAKING PHASE ----------------
            elif st.session_state.phase == "speaking":
                remaining = 40 - int(time.time() - st.session_state.start_time)
                st.error("🎙 Recording Active")
                st.warning(f"Time left: {max(0, remaining)}s")

                # Web Browser audio capture button (replaces pyAudio/SpeechRecognition completely)
                audio_payload = mic_recorder(
                    start_prompt="🎤 Click to Record Answer",
                    stop_prompt="⏹️ Stop Recording",
                    key=f"mic_{idx}",
                    just_once=True
                )
                
                # If they recorded something, let them type/paste the answer since we aren't using an AI transcriber
                if audio_payload:
                    st.toast("Audio recording saved locally on server!", icon="📝")

                # Manual fallback text input or correction arena
                typed_answer = st.text_area("Type or paste your response text below:", 
                                            value=st.session_state.current_transcript)
                st.session_state.current_transcript = typed_answer

                time.sleep(1)
                if remaining <= 0 or st.button("⏩ Submit Answer"):
                    st.session_state.phase = "next"
                st.rerun()

            # ---------------- NEXT ROUTING CONFIG ----------------
            elif st.session_state.phase == "next":
                st.session_state.answers.append(st.session_state.current_transcript)
                st.session_state.q_index += 1
                st.session_state.phase = "thinking"
                st.session_state.start_time = time.time()
                st.session_state.current_transcript = ""
                st.rerun()

        # ================= INTERVIEW EVALUATION SCREEN =================
        else:
            st.success("🎯 Interview Completed")
            
            # Evaluates using your local sentence transformer models
            result = evaluate_interview(st.session_state.questions, st.session_state.answers)
            st.write(result)

            if st.button("Restart"):
                st.session_state.interview_started = False
                st.session_state.q_index = 0
                st.session_state.answers = []
                st.session_state.phase = "idle"
                st.rerun()

    # -------- LOGOUT --------
    if st.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.user_id = None
        st.session_state.name = ""
        st.session_state.interview_started = False
        st.rerun()

# ================= LOGIN / SIGN UP MANAGER =================
else:
    tab1, tab2 = st.tabs(["Login", "Sign Up"])

    with tab1:
        email = st.text_input("Email", key="l1")
        password = st.text_input("Password", type="password", key="l2")

        if st.button("Login"):
            user = login_user(email, password)
            if user:
                st.session_state.logged_in = True
                st.session_state.user_id = user[0]
                st.session_state.name = user[1]
                st.rerun()
            else:
                st.error("Invalid login")

    with tab2:
        name = st.text_input("Name", key="s1")
        email = st.text_input("Email", key="s2")
        password = st.text_input("Password", type="password", key="s3")
        confirm = st.text_input("Confirm", type="password", key="s4")

        if st.button("Sign Up"):
            if password != confirm:
                st.error("Passwords do not match")
            else:
                if create_user(name, email, password):
                    st.success("Account created")
                else:
                    st.error("User exists")
