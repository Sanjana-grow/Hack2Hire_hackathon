import google.generativeai as genai
import json
import os

from dotenv import load_dotenv

load_dotenv()

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

model = genai.GenerativeModel(
    "gemini-2.5-flash"
)


def analyze_resume_jd(
    resume_text,
    jd_text
):

    prompt = f"""
You are an AI hiring evaluator.

Analyze the candidate resume against the job description.

Return ONLY valid JSON.

{{
    "resume_score": 0,
    "matched_skills": [],
    "missing_skills": [],
    "strong_areas": [],
    "weak_areas": [],
    "candidate_level": "",
    "primary_role": "",
    "recommended_start_difficulty": "",
    "recommended_focus_topics": []
}}

Resume:
{resume_text}

Job Description:
{jd_text}
"""

    response = model.generate_content(
        prompt
    )

    text = response.text.strip()

    if text.startswith("```json"):
        text = text.replace(
            "```json",
            ""
        )

        text = text.replace(
            "```",
            ""
        )

    return json.loads(text)