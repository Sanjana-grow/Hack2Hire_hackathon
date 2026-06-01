https://drive.google.com/file/d/1bv-Qov36-bHf6ti39qU9GPlSKnTTZ5eL/view?usp=sharing

 Architectural Approach & Workflow
This system provides an end-to-end automated interview simulation pipeline, utilizing localized Natural Language Processing (NLP) models to parse resumes, map structural job requirement alignments, deliver dynamic questions, and evaluate candidate performance without external API dependencies.

FEATURES:

1. Unified Authentication and State Persistence

* Security: Implements bcrypt password hashing inside a lightweight relational SQLite database configuration to register and authenticate profiles securely.
* State Management: Uses streamlit.session_state vectors to enforce strict operational transitions across an isolated finite state machine from idle to thinking, speaking, next, and finally evaluation.

2. Document Alignment Engine (resume_analyzer.py)

* Ingestion: Extracts raw text arrays from multi-page PDFs using a memory efficient binary stream parser (pypdf).
* Feature Engineering: Compiles text parameters to isolate and evaluate document alignment. It scores matching competencies, identifies key missing skills, and categorizes candidate professional depth into structured tiers like Beginner, Intermediate, and Expert along with an optimal start difficulty.

3. Examination and Interview Framework (interview_engine.py)

* Question Generation: Instantly builds a customized examination syllabus matching the structural profile extracted from the Job Description.
* Dual Channel Interaction: The output uses the client side JavaScript Web Speech API (speechSynthesis) to naturally dictate questions to the candidate directly inside their browser tab. The input integrates HTML5 native audio protocols via streamlit-mic-recorder to isolate user recording workflows safely on cloud servers, backed by an accessible manual typing interface for verification.

4. Localized Response Evaluation

* Semantic Analysis: Once the interview wraps up, the system evaluates responses locally using sentence-transformers text embeddings and scikit-learn similarity matrices.
* Telemetry Reporting: Compiles grading weight vectors to output a transparent structural performance JSON matrix outlining analytical feedback scores instantly.

I have built this for the Hack2Hire event and it helped me deeply understand the way how actual recruitments are done.
