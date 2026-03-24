from django.contrib import admin

from .models import AssessmentAnswer, AssessmentResult, AssessmentSession, EventLog


@admin.register(AssessmentSession)
class AssessmentSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "status", "questionnaire_version", "started_at", "submitted_at")
    search_fields = ("id", "anonymous_user_id", "result_token")
    list_filter = ("status", "questionnaire_version")


@admin.register(AssessmentAnswer)
class AssessmentAnswerAdmin(admin.ModelAdmin):
    list_display = ("session", "question_id", "answer_option", "updated_at")
    list_filter = ("answer_option",)


@admin.register(AssessmentResult)
class AssessmentResultAdmin(admin.ModelAdmin):
    list_display = ("session", "created_at")


@admin.register(EventLog)
class EventLogAdmin(admin.ModelAdmin):
    list_display = ("name", "session", "created_at")
    list_filter = ("name",)
