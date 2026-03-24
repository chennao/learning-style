from django.urls import path

from .views import (
    DailyMetricsView,
    EventBatchView,
    HealthCheckView,
    QuestionnaireView,
    ResultDetailView,
    ResultPdfView,
    SessionStartView,
    SessionSubmitView,
)

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("questionnaire/", QuestionnaireView.as_view(), name="questionnaire"),
    path("sessions/", SessionStartView.as_view(), name="session-start"),
    path("sessions/<uuid:session_id>/submit/", SessionSubmitView.as_view(), name="session-submit"),
    path("results/<str:token>/", ResultDetailView.as_view(), name="result-detail"),
    path("results/<str:token>/pdf/", ResultPdfView.as_view(), name="result-pdf"),
    path("events/", EventBatchView.as_view(), name="event-batch"),
    path("metrics/daily/", DailyMetricsView.as_view(), name="daily-metrics"),
]
