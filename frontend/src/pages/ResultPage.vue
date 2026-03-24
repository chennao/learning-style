<template>
  <main class="page">
    <section v-if="loading" class="panel centered-panel">
      <p>报告生成中...</p>
    </section>

    <section v-else-if="result" class="panel result-panel">
      <div class="result-header">
        <div>
          <p class="eyebrow">Assessment Report</p>
          <h1>你的学习风格分析报告</h1>
          <p class="hero-copy">{{ result.summary }}</p>
        </div>
        <div class="stat-card">
          <span class="meta-label">完成时长</span>
          <strong>{{ result.duration_seconds }} 秒</strong>
        </div>
      </div>

      <section class="dimension-grid">
        <article v-for="dimension in result.dimensions" :key="dimension.dimension_key" class="dimension-card">
          <p class="meta-label">{{ dimension.dimension_name }}</p>
          <h2>{{ dimension.tendency_label }}</h2>
          <p>强度：{{ dimension.strength }}</p>
          <p>{{ dimension.left_label }} {{ dimension.left_count }} / {{ dimension.right_label }} {{ dimension.right_count }}</p>
        </article>
      </section>

      <section class="advice-section">
        <h2>个性化建议</h2>
        <ol class="advice-list">
          <li v-for="item in result.advice" :key="item">{{ item }}</li>
        </ol>
      </section>

      <div class="button-row left-aligned">
        <button class="button button-secondary" @click="restartAssessment">重新测评</button>
        <button class="button button-primary" @click="downloadReport">下载报告 PDF</button>
      </div>
    </section>
  </main>
</template>

<script setup>
import { onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { buildPdfUrl, fetchResult, trackEvents } from '../api/client';
import { clearCurrentSession } from '../utils/storage';
import { showToast } from '../toastStore';

const route = useRoute();
const router = useRouter();
const loading = ref(true);
const result = ref(null);

onMounted(async () => {
  const token = route.params.token;
  try {
    const response = await fetchResult(token);
    result.value = response;
    trackEvents(response.session_id, [{ name: 'result_view', properties: { token } }]);
  } catch (error) {
    showToast(error.message || '结果加载失败。', 'error');
  } finally {
    loading.value = false;
  }
});

function restartAssessment() {
  clearCurrentSession();
  router.push('/');
}

function downloadReport() {
  if (!result.value) {
    return;
  }

  trackEvents(result.value.session_id, [{ name: 'result_pdf_download', properties: { token: result.value.result_token } }]);
  window.open(buildPdfUrl(result.value.result_token), '_blank', 'noopener');
}
</script>
