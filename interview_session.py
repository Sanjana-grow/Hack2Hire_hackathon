import time
from interview_engine import generate_questions, evaluate_interview


class InterviewSession:

    def __init__(self, jd_text=""):
        self.questions = generate_questions(jd_text)
        self.answers = []
        self.index = 0

        self.phase = "think"  # think → record → done
        self.phase_start_time = time.time()

    def current_question(self):
        if self.index < len(self.questions):
            return self.questions[self.index]
        return None

    def is_finished(self):
        return self.index >= len(self.questions)

    def reset_phase(self):
        self.phase_start_time = time.time()

    def next_phase(self):
        if self.phase == "think":
            self.phase = "record"
        elif self.phase == "record":
            self.phase = "done"
        self.reset_phase()

    def submit_answer(self, answer):
        self.answers.append(answer)
        self.index += 1
        self.phase = "think"
        self.reset_phase()

    def result(self):
        return evaluate_interview(self.questions, self.answers)