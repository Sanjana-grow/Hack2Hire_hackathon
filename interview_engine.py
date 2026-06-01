from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")


def generate_questions(jd_text):
    # Phase 4: still rule-based but JD-aware
    return [
        f"Explain your experience related to: {jd_text[:60]}",
        "What are the key skills required in this job?",
        "Describe a project that matches this role.",
        "How do you handle technical challenges?",
        "Why are you a good fit for this position?"
    ]


def score_answer(question, answer):
    if not answer:
        return 0

    q = model.encode(question, normalize_embeddings=True)
    a = model.encode(answer, normalize_embeddings=True)

    score = cosine_similarity([q], [a])[0][0] * 100
    return round(float(score), 2)


def evaluate_interview(questions, answers):
    scores = []
    for q, a in zip(questions, answers):
        scores.append(score_answer(q, a))

    avg = np.mean(scores)
    strengths = []
    weaknesses = []

    # 1. Evaluate Question-by-Question for Specific Feedback
    for i, score in enumerate(scores):
        if score >= 65:
            strengths.append(f"Good performance on Question {i+1} ({score}%)")
        elif score < 40:
            weaknesses.append(f"Needs improvement on Question {i+1} ({score}%)")

    # 2. Determine Overall Level and Next Difficulty Track
    if avg >= 75:
        level = "Strong"
        difficulty = "Hard"
        strengths.append("Overall high conceptual relevance + clarity.")
    elif avg >= 50:
        level = "Average"
        difficulty = "Medium"
        if not strengths:
            strengths.append("Demonstrated a basic baseline understanding.")
        weaknesses.append("Answers need more technical depth and precise coverage.")
    else:
        level = "Weak"
        difficulty = "Easy"
        weaknesses.append("Overall response alignment is poor or answers were too brief.")
        if not strengths:
            # Fallback if no individual question cleared the 65% threshold
            strengths.append("Attempted multiple questions under timed conditions.")

    return {
        "scores": scores,
        "final_score": round(avg, 2),
        "level": level,
        "next_difficulty": difficulty,
        "strengths": strengths,
        "weaknesses": weaknesses
    }