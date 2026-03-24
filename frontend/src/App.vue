<template>
  <div class="app-shell">
    <div v-if="toast.visible" :class="['toast', `toast-${toast.type}`]">{{ toast.message }}</div>
    <router-view />
  </div>
</template>

<script setup>
import { toastState as toast } from './toastStore';
</script>
