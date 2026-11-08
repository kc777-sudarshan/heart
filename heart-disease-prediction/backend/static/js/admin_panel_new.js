document.getElementById('new-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const form = e.target;
  const data = {
    user_id: form.user_id.value,
    prediction: form.prediction.value,
    confidence: form.confidence.value
  };
  const res = await fetch('/admin/predictions', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(data) });
  if (res.status === 201) {
    alert('Created');
    window.location = '/admin';
  } else {
    const j = await res.json();
    alert('Error: ' + (j.error || res.statusText));
  }
});
