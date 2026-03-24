<template>
  <main class="page page-home">
    <section class="panel hero-panel">
      <p class="eyebrow">Solomon Learning Style Assessment</p>
      <h1>在线所罗门学习风格测评器</h1>
      <p class="hero-copy">
        通过 44 道双选题，在约 8 分钟内输出四维度学习风格报告，并提供可执行的学习建议。
      </p>

      <div class="hero-meta">
        <div>
          <span class="meta-label">题量</span>
          <strong>44 题</strong>
        </div>
        <div>
          <span class="meta-label">时长</span>
          <strong>约 8 分钟</strong>
        </div>
        <div>
          <span class="meta-label">结果</span>
          <strong>报告可下载</strong>
        </div>
      </div>

      <ul class="rule-list">
        <li>题目必须全部完成后才能提交。</li>
        <li>系统将自动生成四个维度的倾向与强度。</li>
        <li>测评过程默认匿名，结果仅用于学习风格分析。</li>
      </ul>

      <label class="checkbox-row">
        <input v-model="consentChecked" type="checkbox" />
        <span>我已阅读并同意隐私说明及测评规则</span>
      </label>

      <div class="button-row left-aligned">
        <button class="button button-primary" :disabled="isStarting || !consentChecked" @click="startAssessment">
          {{ isStarting ? '正在进入...' : '开始测评' }}
        </button>
      </div>
    </section>
  </main>
</template>

<script setup>
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

import { createSession, trackEvents } from '../api/client';
import { saveCurrentSession } from '../utils/storage';
import { showToast } from '../toastStore';

const router = useRouter();
const consentChecked = ref(false);
const isStarting = ref(false);

onMounted(() => {
  trackEvents(null, [{ name: 'page_view_home', properties: { source: 'landing' } }]);
});

async function startAssessment() {
  if (!consentChecked.value || isStarting.value) {
    return;
  }

  isStarting.value = true;
  try {
    const session = await createSession();
    saveCurrentSession({
      sessionId: session.session_id,
      questionnaireVersion: session.questionnaire_version,
      answers: {},
      currentQuestionIndex: 0,
      hasSubmitted: false,
    });
    router.push('/assessment');
  } catch (error) {
    showToast(error.message || '开始测评失败，请稍后重试。', 'error');
  } finally {
    isStarting.value = false;
  }
}
</script>
