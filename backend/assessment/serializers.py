from rest_framework import serializers

from .question_bank import QUESTION_BANK

QUESTION_IDS = {question["id"] for question in QUESTION_BANK}


class StartSessionSerializer(serializers.Serializer):
    consent_given = serializers.BooleanField()
    anonymous = serializers.BooleanField(required=False, default=True)

    def validate_consent_given(self, value):
        if not value:
            raise serializers.ValidationError("用户必须先同意隐私说明后才能开始测评。")
        return value


class AnswerItemSerializer(serializers.Serializer):
    question_id = serializers.IntegerField(min_value=1, max_value=max(QUESTION_IDS))
    answer_option = serializers.ChoiceField(choices=["A", "B"])


class SubmitAssessmentSerializer(serializers.Serializer):
    answers = AnswerItemSerializer(many=True, allow_empty=False)

    def validate_answers(self, value):
        ids = [item["question_id"] for item in value]
        if len(ids) != len(set(ids)):
            raise serializers.ValidationError("答案中存在重复题目。")
        unknown_ids = sorted(set(ids) - QUESTION_IDS)
        if unknown_ids:
            raise serializers.ValidationError(f"包含无效题号: {unknown_ids}")
        return value


class EventItemSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    properties = serializers.JSONField(required=False)


class EventBatchSerializer(serializers.Serializer):
    session_id = serializers.UUIDField(required=False, allow_null=True)
    events = EventItemSerializer(many=True, allow_empty=False)
