from datetime import date

from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AssessmentAnswer, AssessmentResult, AssessmentSession, EventLog
from .question_bank import QUESTIONNAIRE_VERSION
from .serializers import EventBatchSerializer, StartSessionSerializer, SubmitAssessmentSerializer
from .services import (
    build_daily_metrics,
    build_questionnaire_payload,
    generate_result_token,
    render_pdf,
    score_answers,
    serialize_result_payload,
)


class HealthCheckView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response({"status": "ok", "questionnaire_version": QUESTIONNAIRE_VERSION})


class QuestionnaireView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(build_questionnaire_payload())


class SessionStartView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = StartSessionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = AssessmentSession.objects.create(
            anonymous_user_id=generate_result_token(),
            questionnaire_version=QUESTIONNAIRE_VERSION,
            consent_given=serializer.validated_data["consent_given"],
        )
        EventLog.objects.create(
            session=session,
            name="assessment_start",
            properties={"anonymous": serializer.validated_data.get("anonymous", True)},
        )
        return Response(
            {
                "session_id": str(session.id),
                "anonymous_user_id": session.anonymous_user_id,
                "questionnaire_version": session.questionnaire_version,
                "status": session.status,
            },
            status=status.HTTP_201_CREATED,
        )


class SessionSubmitView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request, session_id):
        session = get_object_or_404(AssessmentSession, id=session_id)
        serializer = SubmitAssessmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # The first successful submission is the source of truth; later retries only return the stored result.
        if session.status == AssessmentSession.Status.COMPLETED and hasattr(session, "result"):
            return Response(
                {
                    "duplicate_submission": True,
                    "result": serialize_result_payload(session, session.result),
                },
                status=status.HTTP_200_OK,
            )

        answer_map = {
            item["question_id"]: item["answer_option"]
            for item in serializer.validated_data["answers"]
        }

        try:
            scoring = score_answers(answer_map)
        except ValueError as exc:
            error_payload = exc.args[0]
            EventLog.objects.create(
                session=session,
                name="assessment_submit_fail",
                properties=error_payload,
            )
            return Response(error_payload, status=status.HTTP_400_BAD_REQUEST)

        now = timezone.now()
        duration = int((now - session.started_at).total_seconds())
        with transaction.atomic():
            AssessmentAnswer.objects.filter(session=session).delete()
            AssessmentAnswer.objects.bulk_create(
                [
                    AssessmentAnswer(
                        session=session,
                        question_id=question_id,
                        answer_option=answer_option,
                    )
                    for question_id, answer_option in sorted(answer_map.items())
                ]
            )
            session.status = AssessmentSession.Status.COMPLETED
            session.submitted_at = now
            session.duration_seconds = max(duration, 1)
            session.result_token = generate_result_token()
            session.save(update_fields=["status", "submitted_at", "duration_seconds", "result_token", "updated_at"])
            result = AssessmentResult.objects.create(
                session=session,
                dimension_scores=scoring["dimensions"],
                dimension_tendencies=scoring["profile"],
                summary=scoring["summary"],
                advice=scoring["advice"],
            )
            EventLog.objects.create(
                session=session,
                name="assessment_submit_success",
                properties={"duration_seconds": session.duration_seconds},
            )

        return Response({"duplicate_submission": False, "result": serialize_result_payload(session, result)}, status=status.HTTP_201_CREATED)


class ResultDetailView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, token):
        session = get_object_or_404(AssessmentSession.objects.select_related("result"), result_token=token)
        if session.status != AssessmentSession.Status.COMPLETED:
            return Response({"detail": "结果尚不可访问。"}, status=status.HTTP_403_FORBIDDEN)
        return Response(serialize_result_payload(session, session.result))


class ResultPdfView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, token):
        session = get_object_or_404(AssessmentSession.objects.select_related("result"), result_token=token)
        if session.status != AssessmentSession.Status.COMPLETED:
            return Response({"detail": "结果尚不可访问。"}, status=status.HTTP_403_FORBIDDEN)
        pdf_content = render_pdf(session, session.result)
        response = HttpResponse(pdf_content, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="learn-style-report-{session.id}.pdf"'
        return response


class EventBatchView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = EventBatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = None
        session_id = serializer.validated_data.get("session_id")
        if session_id:
            session = AssessmentSession.objects.filter(id=session_id).first()

        EventLog.objects.bulk_create(
            [
                EventLog(
                    session=session,
                    name=item["name"],
                    properties=item.get("properties", {}),
                )
                for item in serializer.validated_data["events"]
            ]
        )
        return Response({"accepted": len(serializer.validated_data["events"])}, status=status.HTTP_202_ACCEPTED)


class DailyMetricsView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        raw_date = request.query_params.get("date")
        target_date = date.fromisoformat(raw_date) if raw_date else timezone.localdate()
        return Response(build_daily_metrics(target_date))
