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
          <p class="result-description">{{ result.profile_description }}</p>
        </div>
        <div class="stat-card">
          <span class="meta-label">完成时长</span>
          <strong>{{ result.duration_seconds }} 秒</strong>
        </div>
      </div>

      <section class="chart-grid">
        <article class="chart-card">
          <div class="chart-card-header">
            <div>
              <p class="meta-label">测评结果图</p>
              <h2>四维度对比直方图</h2>
            </div>
            <p class="chart-caption">展示每个维度左右倾向的答题分布</p>
          </div>

          <div class="bar-chart">
            <div v-for="dimension in dimensions" :key="`${dimension.dimension_key}-bar`" class="bar-group">
              <div class="bar-group-meta">
                <strong>{{ dimension.dimension_name }}</strong>
                <span>{{ dimension.tendency_label }} / 强度{{ dimension.strength }}</span>
              </div>
              <div class="bar-row">
                <span class="bar-label">{{ dimension.left_label }}</span>
                <div class="bar-track-large">
                  <div class="bar-fill bar-fill-left" :style="{ width: `${getBarPercent(dimension.left_count, dimension)}%` }"></div>
                </div>
                <span class="bar-value">{{ dimension.left_count }}</span>
              </div>
              <div class="bar-row">
                <span class="bar-label">{{ dimension.right_label }}</span>
                <div class="bar-track-large">
                  <div class="bar-fill bar-fill-right" :style="{ width: `${getBarPercent(dimension.right_count, dimension)}%` }"></div>
                </div>
                <span class="bar-value">{{ dimension.right_count }}</span>
              </div>
            </div>
          </div>
        </article>

        <article class="chart-card">
          <div class="chart-card-header">
            <div>
              <p class="meta-label">测评结果图</p>
              <h2>学习风格雷达图</h2>
            </div>
            <p class="chart-caption">展示各维度主导倾向的显著程度</p>
          </div>

          <div class="radar-wrapper">
            <svg viewBox="0 0 320 320" class="radar-svg" role="img" aria-label="学习风格雷达图">
              <polygon
                v-for="level in radarLevels"
                :key="`grid-${level}`"
                :points="buildRadarGrid(level)"
                class="radar-grid"
              />
              <line
                v-for="axis in radarAxes"
                :key="axis.key"
                :x1="radarCenter"
                :y1="radarCenter"
                :x2="axis.x"
                :y2="axis.y"
                class="radar-axis"
              />
              <polygon :points="radarAreaPoints" class="radar-area" />
              <circle
                v-for="point in radarDataPoints"
                :key="point.key"
                :cx="point.x"
                :cy="point.y"
                r="4"
                class="radar-dot"
              />
              <text
                v-for="axis in radarLabelPoints"
                :key="`${axis.key}-label`"
                :x="axis.x"
                :y="axis.y"
                class="radar-label"
              >
                {{ axis.label }}
              </text>
            </svg>
          </div>

          <ul class="radar-legend">
            <li v-for="dimension in dimensions" :key="`${dimension.dimension_key}-legend`">
              <span class="legend-name">{{ dimension.dimension_name }}</span>
              <span class="legend-value">{{ getRadarPercent(dimension) }}%</span>
            </li>
          </ul>
        </article>
      </section>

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
import { computed, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { buildPdfUrl, fetchResult, trackEvents } from '../api/client';
import { clearCurrentSession } from '../utils/storage';
import { showToast } from '../toastStore';

const route = useRoute();
const router = useRouter();
const loading = ref(true);
const result = ref(null);
const radarCenter = 160;
const radarRadius = 96;
const radarLevels = [0.25, 0.5, 0.75, 1];

const dimensions = computed(() => result.value?.dimensions || []);
const radarAxes = computed(() => {
  return dimensions.value.map((dimension, index) => {
    const angle = (-Math.PI / 2) + (index * Math.PI * 2) / Math.max(dimensions.value.length, 1);
    return {
      key: dimension.dimension_key,
      label: dimension.tendency_label,
      x: radarCenter + Math.cos(angle) * radarRadius,
      y: radarCenter + Math.sin(angle) * radarRadius,
      angle,
    };
  });
});
const radarLabelPoints = computed(() => {
  return radarAxes.value.map((axis) => ({
    ...axis,
    x: radarCenter + Math.cos(axis.angle) * (radarRadius + 28),
    y: radarCenter + Math.sin(axis.angle) * (radarRadius + 28),
  }));
});
const radarDataPoints = computed(() => {
  return dimensions.value.map((dimension, index) => {
    const angle = (-Math.PI / 2) + (index * Math.PI * 2) / Math.max(dimensions.value.length, 1);
    const valueRadius = (getRadarPercent(dimension) / 100) * radarRadius;
    return {
      key: dimension.dimension_key,
      x: radarCenter + Math.cos(angle) * valueRadius,
      y: radarCenter + Math.sin(angle) * valueRadius,
    };
  });
});
const radarAreaPoints = computed(() => radarDataPoints.value.map((point) => `${point.x},${point.y}`).join(' '));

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

function getDimensionTotal(dimension) {
  return dimension.total_questions || (dimension.left_count + dimension.right_count) || 11;
}

function getBarPercent(value, dimension) {
  return Math.round((value / getDimensionTotal(dimension)) * 100);
}

function getRadarPercent(dimension) {
  const dominant = Math.max(dimension.left_count, dimension.right_count);
  return Math.round((dominant / getDimensionTotal(dimension)) * 100);
}

function buildRadarGrid(level) {
  return radarAxes.value
    .map((axis) => {
      const x = radarCenter + Math.cos(axis.angle) * radarRadius * level;
      const y = radarCenter + Math.sin(axis.angle) * radarRadius * level;
      return `${x},${y}`;
    })
    .join(' ');
}

function downloadReport() {
  if (!result.value) {
    return;
  }

  trackEvents(result.value.session_id, [{ name: 'result_pdf_download', properties: { token: result.value.result_token } }]);
  window.open(buildPdfUrl(result.value.result_token), '_blank', 'noopener');
}
</script>
