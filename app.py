import streamlit as st
import sqlite3
import bcrypt
import json
import os
import time

from pypdf import PdfReader
from resume_analyzer import analyze_resume_jd
from interview_engine import generate_questions, evaluate_interview

# Safe import for voice recording component
try:
    from voice_recorder import record_voice
except ImportError:
    # Fallback to standard speech recognition if custom module isn't loaded properly
    import speech_recognition as sr
    def record_voice(timeout=40):
        r = sr.Recognizer()
        with sr.Microphone() as source:
            try:
                audio = r.listen(source, timeout=timeout, phrase_time_limit=10)
                return r.recognize_google(audio)
            except Exception:
                return ""

os.environ["TRANSFORMERS_NO_TORCHVISION"] = "1"

# ---------------- BROWSER AUDIO COMPONENT ----------------
def browser_speak(text):
    """Uses HTML/JS hack to speak directly from the user's web browser window"""
    html_code = f"""
    <script>
        var msg = new SpeechSynthesisUtterance("{text}");
        window.speechSynthesis.speak(msg);
    </script>
    """
    st.components.v1.html(html_code, height=0, width=0)

# ---------------- DATABASE ----------------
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

# ---------------- PDF EXTRACTOR ----------------
def extract_text(pdf_file):
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

# ---------------- AUTH FUNCTIONS ----------------
def create_user(name, email, password):
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    try:
        cursor.execute("INSERT INTO users VALUES (NULL,?,?,?)", (name, email, hashed))
        conn.commit()
        return True
    except:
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
        json.dumps(result["matched_skills"]),
        json.dumps(result["missing_skills"]),
        json.dumps(result["strong_areas"]),
        json.dumps(result["weak_areas"]),
        result["candidate_level"],
        result["recommended_start_difficulty"]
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
if "phase" not in st.session_state: st.session_state.phase = "idle"   # thinking -> speaking -> next
if "start_time" not in st.session_state: st.session_state.start_time = None
if "current_transcript" not in st.session_state: st.session_state.current_transcript = ""
if "last_spoken_idx" not in st.session_state: st.session_state.last_spoken_idx = -1

# ---------------- UI CONFIG ----------------
st.set_page_config(page_title="Hack2Hire", page_icon="🤖")
st.title("🤖 AI Interview System")

# ================= DASHBOARD VIEW =================
if st.session_state.logged_in:
    st.sidebar.write(f"👤 **User:** {st.session_state.name}")
    if st.sidebar.button("🚪 Logout"):
        st.session_state.logged_in = False
        st.session_state.user_id = None
        st.session_state.name = ""
        st.session_state.interview_started = False
        st.rerun()

    if not st.session_state.interview_started:
        st.subheader("Upload Resume & Job Description")
        resume_file = st.file_uploader("Resume PDF", type=["pdf"], key="r1")
        jd_file = st.file_uploader("JD PDF", type=["pdf"], key="j1")

        jd_text_context = ""
        if resume_file and jd_file:
            if st.button("📊 Run Analysis"):
                with st.spinner("Analyzing profile compatibility..."):
                    resume_text = extract_text(resume_file)
                    jd_text_context = extract_text(jd_file)
                    result = analyze_resume_jd(resume_text, jd_text_context)
                    save_result(st.session_state.user_id, result)
                    st.success("Analysis Done!")
                    st.json(result)

        st.divider()
        st.subheader("Ready to begin?")
        if st.button("🎤 Start Technical Interview"):
            # Grab real text from JD parser if available, else blank default
            st.session_state.questions = generate_questions("Python Developer Profile Requirement")
            st.session_state.q_index = 0
            st.session_state.answers = []
            st.session_state.interview_started = True
            st.session_state.phase = "thinking"
            st.session_state.start_time = time.time()
            st.session_state.current_transcript = ""
            st.session_state.last_spoken_idx = -1
            st.rerun()

    # ================= INTERVIEW LIVE SYSTEM =================
    if st.session_state.interview_started:
        idx = st.session_state.q_index
        questions = st.session_state.questions

        if idx < len(questions):
            q = questions[idx]
            st.subheader(f"📋 Question {idx+1} of {len(questions)}")
            
            # --- Browser Audio Output Trigger ---
            if st.session_state.last_spoken_idx != idx:
                browser_speak(q)
                st.session_state.last_spoken_idx = idx

            st.info(f"**Question:** {q}")

            # ---------------- THINKING PHASE ----------------
            if st.session_state.phase == "thinking":
                elapsed = int(time.time() - st.session_state.start_time)
                remaining = 25 - elapsed

                st.write("🧠 **Preparation Phase**: Structure your approach thoughts.")
                st.progress(max(0, min(100, int((elapsed / 25) * 100))))
                st.metric(label="Time Remaining to Think", value=f"{max(0, remaining)} seconds")

                time.sleep(1)
                if remaining <= 0:
                    st.session_state.phase = "speaking"
                    st.session_state.start_time = time.time()
                st.rerun()

            # ---------------- SPEAKING PHASE ----------------
            elif st.session_state.phase == "speaking":
                elapsed = int(time.time() - st.session_state.start_time)
                remaining = 40 - elapsed

                st.error("🎙️ **Recording Environment Active**")
                st.progress(max(0, min(100, int((elapsed / 40) * 100))))
                st.metric(label="Speech Windows Remaining", value=f"{max(0, remaining)} seconds")

                # Audio Recording Action
                col1, col2 = st.columns([1, 2])
                with col1:
                    if st.button("🔴 Click to Record Voice"):
                        with st.spinner("Listening closely... Speak now!"):
                            text = record_voice(timeout=10)
                            if text:
                                st.session_state.current_transcript = text
                                st.toast("Voice audio captured successfully!", icon="✅")
                            else:
                                st.toast("No sound detected. Try typing below.", icon="⚠️")

                # Fallback manual layout verification
                with col2:
                    typed_text = st.text_area("Or refine/type response manually here:", 
                                              value=st.session_state.current_transcript)
                    if typed_text != st.session_state.current_transcript:
                        st.session_state.current_transcript = typed_text

                st.markdown("### Preview Draft Text")
                if st.session_state.current_transcript:
                    st.code(st.session_state.current_transcript, language="text")
                else:
                    st.caption("*No answer recorded yet. Click record above or type directly.*")

                # Timer ticking mechanics
                time.sleep(1)
                if remaining <= 0 or st.button("⏩ Submit and Next Question"):
                    st.session_state.phase = "next"
                st.rerun()

            # ---------------- TRANSITION LOGIC ----------------
            elif st.session_state.phase == "next":
                # Ensure something is sent rather than completely empty space
                final_ans = st.session_state.current_transcript if st.session_state.current_transcript.strip() else "No verbal submission"
                st.session_state.answers.append(final_ans)
                
                st.session_state.q_index += 1
                st.session_state.phase = "thinking"
                st.session_state.start_time = time.time()
                st.session_state.current_transcript = ""
                st.rerun()

        # ---------------- EVALUATION COMPLETION ----------------
        else:
            st.success("🎯 Interview Completed Successfully!")
            
            with st.spinner("Evaluating runtime performance matrices..."):
                result = evaluate_interview(
                    st.session_state.questions,
                    st.session_state.answers
                )

            st.write("### Assessment Results Breakdown")
            st.json(result)

            if st.button("🔄 Try Another Run"):
                st.session_state.interview_started = False
                st.session_state.q_index = 0
                st.session_state.answers = []
                st.session_state.phase = "idle"
                st.rerun()

# ================= LOGIN / REGISTRATION SYSTEM =================
else:
    tab1, tab2 = st.tabs(["🔒 Secure Login", "📝 New Account Creation"])

    with tab1:
        email = st.text_input("Registered Email Address", key="l1")
        password = st.text_input("Account Password", type="password", key="l2")

        if st.button("Verify Identity"):
            user = login_user(email, password)
            if user:
                st.session_state.logged_in = True
                st.session_state.user_id = user[0]
                st.session_state.name = user[1]
                st.rerun()
            else:
                st.error("Invalid credentials supplied.")

    with tab2:
        name = st.text_input("Preferred Name", key="s1")
        email = st.text_input("Email Address", key="s2")
        password = st.text_input("Password Token", type="password", key="s3")
        confirm = st.text_input("Verify Password Token", type="password", key="s4")

        if st.button("Complete Sign Up"):
            if password != confirm:
                st.error("Password string signatures mismatch.")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters.")
            else:
                if create_user(name, email, password):
                    st.success("Account initialized! Proceed to Login.")
                else:
                    st.error("User database index collision (Email already exists).")
