import uuid

from django.db import models


class AssessmentSession(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "进行中"
        COMPLETED = "completed", "已完成"
        FAILED = "failed", "失败"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    anonymous_user_id = models.CharField(max_length=64, db_index=True)
    questionnaire_version = models.CharField(max_length=32)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    consent_given = models.BooleanField(default=False)
    result_token = models.CharField(max_length=128, unique=True, null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.id} ({self.status})"


class AssessmentAnswer(models.Model):
    session = models.ForeignKey(AssessmentSession, related_name="answers", on_delete=models.CASCADE)
    question_id = models.PositiveSmallIntegerField()
    answer_option = models.CharField(max_length=1)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("session", "question_id")
        ordering = ["question_id"]

    def __str__(self):
        return f"{self.session_id}-{self.question_id}:{self.answer_option}"


class AssessmentResult(models.Model):
    session = models.OneToOneField(AssessmentSession, related_name="result", on_delete=models.CASCADE)
    dimension_scores = models.JSONField()
    dimension_tendencies = models.JSONField()
    summary = models.TextField()
    advice = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Result for {self.session_id}"


class EventLog(models.Model):
    session = models.ForeignKey(AssessmentSession, related_name="events", on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=100, db_index=True)
    properties = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
