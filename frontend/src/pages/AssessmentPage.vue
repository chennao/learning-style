<template>
  <main class="page">
    <section v-if="loading" class="panel centered-panel">
      <p>题目加载中...</p>
    </section>

    <section v-else-if="question" class="panel assessment-panel">
      <div class="progress-header">
        <div>
          <span class="meta-label">进度</span>
          <strong>第{{ currentQuestionNumber }}题 / 共{{ totalQuestions }}题</strong>
        </div>
        <div class="progress-track">
          <div class="progress-fill" :style="{ width: `${progressPercent}%` }"></div>
        </div>
      </div>

      <h2 class="question-title">问题：{{ question.prompt }}</h2>

      <div class="option-list">
        <label class="option-card" :class="{ selected: currentAnswer === 'A' }">
          <input v-model="currentAnswer" type="radio" value="A" @change="selectAnswer('A')" />
          <span>A. {{ question.option_a }}</span>
        </label>
        <label class="option-card" :class="{ selected: currentAnswer === 'B' }">
          <input v-model="currentAnswer" type="radio" value="B" @change="selectAnswer('B')" />
          <span>B. {{ question.option_b }}</span>
        </label>
      </div>

      <div class="button-row spread">
        <button class="button button-secondary" :disabled="currentQuestionIndex === 0" @click="goPrevious">
          上一题
        </button>
        <button v-if="!isLastQuestion" class="button button-primary" @click="goNext">
          下一题
        </button>
        <button v-else class="button button-primary" :disabled="submitting" @click="submitAll">
          {{ submitting ? '提交中...' : '提交答案' }}
        </button>
      </div>
    </section>
  </main>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { useRouter } from 'vue-router';

import { fetchQuestionnaire, submitAssessment, trackEvents } from '../api/client';
import { clearCurrentSession, loadCurrentSession, saveCurrentSession } from '../utils/storage';
import { showToast } from '../toastStore';

const router = useRouter();
const loading = ref(true);
const submitting = ref(false);
const questionnaire = ref([]);
const currentQuestionIndex = ref(0);
const answers = ref({});
const session = ref(null);

const totalQuestions = computed(() => questionnaire.value.length);
const question = computed(() => questionnaire.value[currentQuestionIndex.value] || null);
const currentQuestionNumber = computed(() => currentQuestionIndex.value + 1);
const isLastQuestion = computed(() => currentQuestionNumber.value === totalQuestions.value);
const progressPercent = computed(() => {
  if (!totalQuestions.value) {
    return 0;
  }
  return Math.round((currentQuestionNumber.value / totalQuestions.value) * 100);
});
const currentAnswer = computed({
  get() {
    return question.value ? answers.value[question.value.id] || '' : '';
  },
  set(value) {
    if (question.value) {
      answers.value = { ...answers.value, [question.value.id]: value };
    }
  },
});

function persistLocalState() {
  // Persist progress locally so refreshes do not force users to restart the assessment.
  if (!session.value) {
    return;
  }

  saveCurrentSession({
    sessionId: session.value.sessionId,
    questionnaireVersion: session.value.questionnaireVersion,
    answers: answers.value,
    currentQuestionIndex: currentQuestionIndex.value,
    hasSubmitted: false,
  });
}

function beforeUnloadHandler(event) {
  if (session.value && !session.value.hasSubmitted) {
    event.preventDefault();
    event.returnValue = '';
  }
}

onMounted(async () => {
  session.value = loadCurrentSession();
  if (!session.value?.sessionId) {
    router.replace('/');
    return;
  }

  answers.value = session.value.answers || {};
  currentQuestionIndex.value = session.value.currentQuestionIndex || 0;
  window.addEventListener('beforeunload', beforeUnloadHandler);

  try {
    const response = await fetchQuestionnaire();
    questionnaire.value = response.questions;
  } catch (error) {
    showToast(error.message || '题目加载失败，请刷新重试。', 'error');
  } finally {
    loading.value = false;
  }
});

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', beforeUnloadHandler);
});

watch([answers, currentQuestionIndex], persistLocalState, { deep: true });

function selectAnswer(option) {
  if (!question.value || !session.value) {
    return;
  }

  answers.value = { ...answers.value, [question.value.id]: option };
  trackEvents(session.value.sessionId, [
    {
      name: 'question_answered',
      properties: {
        question_id: question.value.id,
        answer_option: option,
        answered_count: Object.keys(answers.value).length,
      },
    },
  ]);
}

function goPrevious() {
  if (currentQuestionIndex.value > 0) {
    currentQuestionIndex.value -= 1;
  }
}

function goNext() {
  if (!question.value) {
    return;
  }
  if (!answers.value[question.value.id]) {
    showToast('请先选择当前题目的答案。', 'error');
    return;
  }
  if (currentQuestionIndex.value < totalQuestions.value - 1) {
    currentQuestionIndex.value += 1;
  }
}

async function submitAll() {
  if (!session.value || submitting.value) {
    return;
  }

  // Submit is blocked until all 44 questions are answered, matching the PRD acceptance criteria.
  const unansweredQuestion = questionnaire.value.find((item) => !answers.value[item.id]);
  if (unansweredQuestion) {
    currentQuestionIndex.value = questionnaire.value.findIndex((item) => item.id === unansweredQuestion.id);
    showToast(`还有未完成题目，请先完成第 ${unansweredQuestion.id} 题。`, 'error');
    return;
  }

  submitting.value = true;
  const payload = questionnaire.value.map((item) => ({
    question_id: item.id,
    answer_option: answers.value[item.id],
  }));

  trackEvents(session.value.sessionId, [
    {
      name: 'assessment_submit',
      properties: { answer_count: payload.length },
    },
  ]);

  try {
    const response = await submitAssessment(session.value.sessionId, payload);
    clearCurrentSession();
    session.value.hasSubmitted = true;
    router.push(`/result/${response.result.result_token}`);
  } catch (error) {
    const fallbackMessage = error.payload?.unanswered_count
      ? `仍有 ${error.payload.unanswered_count} 道题未完成，请继续作答。`
      : '提交失败，请稍后重试。';
    showToast(fallbackMessage, 'error');
    trackEvents(session.value.sessionId, [
      {
        name: 'assessment_submit_fail',
        properties: error.payload || { message: error.message },
      },
    ]);
  } finally {
    submitting.value = false;
  }
}
</script>
