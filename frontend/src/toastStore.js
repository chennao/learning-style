import { reactive } from 'vue';

export const toastState = reactive({
  visible: false,
  message: '',
  type: 'info',
});

let hideTimer = null;

export function showToast(message, type = 'info') {
  toastState.message = message;
  toastState.type = type;
  toastState.visible = true;

  if (hideTimer) {
    window.clearTimeout(hideTimer);
  }

  hideTimer = window.setTimeout(() => {
    toastState.visible = false;
  }, 2000);
}
