// Enable Bootstrap auto-dismiss for alerts after 5s
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.alert').forEach(function (alertEl) {
    setTimeout(function () {
      const alert = bootstrap.Alert.getOrCreateInstance(alertEl);
      if (alert) alert.close();
    }, 6000);
  });
});

function showPredictionNotification(notification) {
  if (!notification) return;

  const notificationLink = notification.open_url || (notification.id
    ? '/notifications/' + notification.id + '/open'
    : notification.link);

  const count = document.getElementById('notification-count');
  if (count) {
    const currentCount = Number.parseInt(count.textContent, 10) || 0;
    count.textContent = currentCount + 1;
    count.classList.remove('d-none');
  }

  const container = document.getElementById('notification-toast-container');
  if (!container) return;
  const toast = document.createElement('div');
  toast.className = 'alert alert-success shadow-sm';
  toast.setAttribute('role', 'status');
  toast.innerHTML = '<strong>🔔 ' + notification.title + '</strong><br>' +
    '<a href="' + notificationLink + '" class="alert-link">' + notification.message + '</a>';
  container.appendChild(toast);
  window.setTimeout(function () { toast.remove(); }, 10000);
}
