import { createRouter, createWebHistory } from 'vue-router';

import AssessmentPage from '../pages/AssessmentPage.vue';
import HomePage from '../pages/HomePage.vue';
import ResultPage from '../pages/ResultPage.vue';

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomePage },
    { path: '/assessment', name: 'assessment', component: AssessmentPage },
    { path: '/result/:token', name: 'result', component: ResultPage, props: true },
  ],
});

export default router;
