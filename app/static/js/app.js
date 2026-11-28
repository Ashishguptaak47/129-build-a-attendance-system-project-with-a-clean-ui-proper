// UI Interactions for AttendX
function toggleModal(modalId) {
  const el = document.getElementById(modalId);
  if (el) {
    el.classList.toggle('hidden');
  }
}

// Fast batch selector for Roll Call page
function markAll(status) {
  const radios = document.querySelectorAll(`input[type="radio"][value="${status}"]`);
  radios.forEach(radio => {
    radio.checked = true;
    // Trigger change event if needed
    radio.dispatchEvent(new Event('change'));
  });
}

// Auto dismiss alerts after 5 seconds
document.addEventListener('DOMContentLoaded', () => {
  const toasts = document.querySelectorAll('#toast-container > div');
  if (toasts.length > 0) {
    setTimeout(() => {
      toasts.forEach(t => t.style.display = 'none');
    }, 4500);
  }
});
