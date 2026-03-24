from django.test import TestCase
from rest_framework.test import APIClient

from .models import AssessmentSession
from .services import build_profile_description, score_answers, wrap_text_lines


class AssessmentApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def build_answers(self, option="A"):
        return [{"question_id": question_id, "answer_option": option} for question_id in range(1, 45)]

    def test_scoring_is_stable_for_same_answer_set(self):
        answer_map = {question_id: "A" for question_id in range(1, 45)}
        baseline = score_answers(answer_map)
        for _ in range(1000):
            self.assertEqual(score_answers(answer_map), baseline)

    def test_submit_rejects_incomplete_answers(self):
        start_response = self.client.post("/api/v1/sessions/", {"consent_given": True}, format="json")
        session_id = start_response.json()["session_id"]
        payload = {"answers": self.build_answers()[:-1]}
        submit_response = self.client.post(f"/api/v1/sessions/{session_id}/submit/", payload, format="json")
        self.assertEqual(submit_response.status_code, 400)
        self.assertEqual(submit_response.json()["unanswered_count"], 1)
        self.assertEqual(submit_response.json()["first_unanswered_question_id"], 44)

    def test_result_requires_completed_session(self):
        start_response = self.client.post("/api/v1/sessions/", {"consent_given": True}, format="json")
        session_id = start_response.json()["session_id"]
        session = AssessmentSession.objects.get(id=session_id)
        self.assertIsNone(session.result_token)
        result_response = self.client.get("/api/v1/results/invalid-token/")
        self.assertEqual(result_response.status_code, 404)

    def test_submit_and_download_pdf(self):
        start_response = self.client.post("/api/v1/sessions/", {"consent_given": True}, format="json")
        session_id = start_response.json()["session_id"]
        submit_response = self.client.post(
            f"/api/v1/sessions/{session_id}/submit/",
            {"answers": self.build_answers("A")},
            format="json",
        )
        self.assertEqual(submit_response.status_code, 201)
        token = submit_response.json()["result"]["result_token"]
        pdf_response = self.client.get(f"/api/v1/results/{token}/pdf/")
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response["Content-Type"], "application/pdf")

    def test_wrap_text_lines_wraps_long_text(self):
        lines = wrap_text_lines(
            "这是一段用于验证 PDF 自动换行行为的长文本。" * 8,
            "Helvetica",
            10,
            120,
        )
        self.assertGreater(len(lines), 1)

    def test_profile_description_contains_all_dimensions(self):
        scoring = score_answers({question_id: "A" for question_id in range(1, 45)})
        description = build_profile_description(scoring["dimensions"])
        self.assertIn("主动型 vs 反思型", description)
        self.assertIn("感知型 vs 直觉型", description)
        self.assertIn("视觉型 vs 言语型", description)
        self.assertIn("序列型 vs 整体型", description)
