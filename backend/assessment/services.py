import io
import secrets
from collections import defaultdict
from datetime import datetime

from django.conf import settings
from django.db.models import Count
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfgen import canvas

from .models import AssessmentSession, EventLog
from .question_bank import QUESTION_BANK, QUESTIONNAIRE_VERSION

DIMENSION_METADATA = {
    "active_reflective": {
        "name": "主动型 vs 反思型",
        "left": "active",
        "left_label": "主动型",
        "right": "reflective",
        "right_label": "反思型",
        "left_advice": "学新知识时先做一个小实验或练习题，用输出驱动理解。",
        "right_advice": "先用 5 分钟梳理概念和边界，再进入练习，能更稳定地提升准确率。",
    },
    "sensing_intuitive": {
        "name": "感知型 vs 直觉型",
        "left": "sensing",
        "left_label": "感知型",
        "right": "intuitive",
        "right_label": "直觉型",
        "left_advice": "优先使用案例、步骤清单和标准题型，建立扎实的应用基础。",
        "right_advice": "先搭建原理框架，再回到例题验证，有助于保持学习兴趣和深度。",
    },
    "visual_verbal": {
        "name": "视觉型 vs 言语型",
        "left": "visual",
        "left_label": "视觉型",
        "right": "verbal",
        "right_label": "言语型",
        "left_advice": "将重点知识改写成流程图、表格或思维导图，记忆和检索会更高效。",
        "right_advice": "通过讲解、复述和文字总结来巩固知识，能显著提升理解深度。",
    },
    "sequential_global": {
        "name": "序列型 vs 整体型",
        "left": "sequential",
        "left_label": "序列型",
        "right": "global",
        "right_label": "整体型",
        "left_advice": "将任务拆解成里程碑逐步推进，并在每一步做小结。",
        "right_advice": "先建立全局框架图，再回填关键细节，能更快形成整体把握。",
    },
}

QUESTION_MAP = {question["id"]: question for question in QUESTION_BANK}


def build_questionnaire_payload():
    return {
        "questionnaire_version": QUESTIONNAIRE_VERSION,
        "total_questions": len(QUESTION_BANK),
        "estimated_duration_minutes": 8,
        "questions": [
            {
                "id": question["id"],
                "prompt": question["prompt"],
                "option_a": question["option_a"],
                "option_b": question["option_b"],
            }
            for question in QUESTION_BANK
        ],
    }


def get_unanswered_question_ids(answer_map):
    all_ids = set(QUESTION_MAP.keys())
    answered_ids = set(answer_map.keys())
    return sorted(all_ids - answered_ids)


def classify_strength(score_gap):
    if score_gap <= 3:
        return "弱"
    if score_gap <= 7:
        return "中"
    return "强"


def score_answers(answer_map):
    # The scoring engine is intentionally pure so the same answer set always yields the same result.
    unanswered = get_unanswered_question_ids(answer_map)
    if unanswered:
        raise ValueError({
            "message": "答案不完整。",
            "unanswered_count": len(unanswered),
            "first_unanswered_question_id": unanswered[0],
        })

    tallies = {dimension: defaultdict(int) for dimension in DIMENSION_METADATA}
    for question_id, answer_option in answer_map.items():
        question = QUESTION_MAP[question_id]
        selected_pole = question["pole_a"] if answer_option == "A" else question["pole_b"]
        tallies[question["dimension"]][selected_pole] += 1

    dimensions = []
    advice = []
    dominant_dimension = None
    dominant_gap = -1
    profile = {}

    for dimension_key, metadata in DIMENSION_METADATA.items():
        left_count = tallies[dimension_key][metadata["left"]]
        right_count = tallies[dimension_key][metadata["right"]]
        tendency = metadata["left"] if left_count >= right_count else metadata["right"]
        tendency_label = metadata["left_label"] if tendency == metadata["left"] else metadata["right_label"]
        score_gap = abs(left_count - right_count)
        strength = classify_strength(score_gap)
        dimensions.append(
            {
                "dimension_key": dimension_key,
                "dimension_name": metadata["name"],
                "left_label": metadata["left_label"],
                "right_label": metadata["right_label"],
                "left_count": left_count,
                "right_count": right_count,
                "tendency": tendency,
                "tendency_label": tendency_label,
                "score_gap": score_gap,
                "strength": strength,
            }
        )
        advice.append(metadata["left_advice"] if tendency == metadata["left"] else metadata["right_advice"])
        profile[dimension_key] = tendency
        if score_gap > dominant_gap:
            dominant_gap = score_gap
            dominant_dimension = (metadata["name"], tendency_label, strength)

    summary = (
        f"你的学习风格画像已生成。当前最明显的倾向是 {dominant_dimension[0]} 中的"
        f"“{dominant_dimension[1]}”，强度为{dominant_dimension[2]}。建议将结果视为偏好参考，"
        "在学习实践中持续校准适合自己的方法。"
    )

    return {
        "questionnaire_version": QUESTIONNAIRE_VERSION,
        "summary": summary,
        "dimensions": dimensions,
        "advice": advice,
        "profile": profile,
    }


def generate_result_token():
    return secrets.token_urlsafe(24)


def serialize_result_payload(session, result):
    frontend_base = settings.ASSESSMENT_FRONTEND_BASE_URL.rstrip("/")
    return {
        "session_id": str(session.id),
        "questionnaire_version": session.questionnaire_version,
        "status": session.status,
        "submitted_at": session.submitted_at,
        "duration_seconds": session.duration_seconds,
        "result_token": session.result_token,
        "result_url": f"{frontend_base}/result/{session.result_token}",
        "pdf_url": f"/api/v1/results/{session.result_token}/pdf/",
        "summary": result.summary,
        "dimensions": result.dimension_scores,
        "profile": result.dimension_tendencies,
        "advice": result.advice,
    }


def register_pdf_font():
    try:
        pdfmetrics.getFont("STSong-Light")
    except KeyError:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))


def render_pdf(session, result):
    # Use a built-in CID font so the exported report can render Chinese text without bundling extra font files.
    register_pdf_font()
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle("学习风格测评报告")
    pdf.setAuthor("在线所罗门学习风格测评器")
    pdf.setFont("STSong-Light", 18)
    pdf.drawString(48, 800, "学习风格测评报告")
    pdf.setFont("STSong-Light", 10)
    pdf.drawString(48, 780, f"会话ID: {session.id}")
    pdf.drawString(48, 764, f"题库版本: {session.questionnaire_version}")
    submitted_at = timezone.localtime(session.submitted_at).strftime("%Y-%m-%d %H:%M:%S") if session.submitted_at else "-"
    pdf.drawString(48, 748, f"提交时间: {submitted_at}")
    pdf.drawString(48, 732, f"完成用时: {session.duration_seconds} 秒")

    text = pdf.beginText(48, 704)
    text.setFont("STSong-Light", 12)
    text.textLine("结果概览")
    text.setFont("STSong-Light", 10)
    text.textLine(result.summary)
    text.textLine("")
    text.setFont("STSong-Light", 12)
    text.textLine("四维度结果")
    text.setFont("STSong-Light", 10)
    for dimension in result.dimension_scores:
        text.textLine(
            f"- {dimension['dimension_name']}：{dimension['tendency_label']}（强度：{dimension['strength']}，"
            f"左侧 {dimension['left_count']} / 右侧 {dimension['right_count']}）"
        )
    text.textLine("")
    text.setFont("STSong-Light", 12)
    text.textLine("个性化建议")
    text.setFont("STSong-Light", 10)
    for index, item in enumerate(result.advice, start=1):
        text.textLine(f"{index}. {item}")
    pdf.drawText(text)
    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()


def build_daily_metrics(target_date):
    started_sessions = AssessmentSession.objects.filter(started_at__date=target_date)
    completed_sessions = started_sessions.filter(status=AssessmentSession.Status.COMPLETED)
    event_counts = EventLog.objects.filter(created_at__date=target_date).values("name").annotate(total=Count("id"))
    events = {item["name"]: item["total"] for item in event_counts}
    start_count = started_sessions.count()
    complete_count = completed_sessions.count()
    completion_rate = round((complete_count / start_count) * 100, 2) if start_count else 0
    return {
        "date": target_date.isoformat(),
        "started_sessions": start_count,
        "completed_sessions": complete_count,
        "completion_rate": completion_rate,
        "event_counts": events,
    }
