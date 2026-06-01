from skills import TECH_SKILLS

from sentence_transformers import SentenceTransformer

from sklearn.metrics.pairwise import cosine_similarity


model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)


def extract_skills(text):

    skills_found = []

    text = text.lower()

    for skill in TECH_SKILLS:

        if skill.lower() in text:

            skills_found.append(skill)

    return skills_found


def semantic_match_score(
    resume_text,
    jd_text
):

    resume_embedding = model.encode(
        [resume_text]
    )

    jd_embedding = model.encode(
        [jd_text]
    )

    similarity = cosine_similarity(
        resume_embedding,
        jd_embedding
    )[0][0]

    return round(
        similarity * 100,
        2
    )


def analyze_resume_jd(
    resume_text,
    jd_text
):

    resume_skills = extract_skills(
        resume_text
    )

    jd_skills = extract_skills(
        jd_text
    )

    matched_skills = []

    missing_skills = []

    for skill in jd_skills:

        if skill in resume_skills:

            matched_skills.append(
                skill
            )

        else:

            missing_skills.append(
                skill
            )

    score = semantic_match_score(
        resume_text,
        jd_text
    )

    if score >= 80:

        level = "Advanced"
        difficulty = "Hard"

    elif score >= 60:

        level = "Intermediate"
        difficulty = "Medium"

    else:

        level = "Beginner"
        difficulty = "Easy"

    result = {

        "resume_score": score,

        "matched_skills":
            matched_skills,

        "missing_skills":
            missing_skills,

        "strong_areas":
            matched_skills,

        "weak_areas":
            missing_skills,

        "candidate_level":
            level,

        "recommended_start_difficulty":
            difficulty
    }

    return result