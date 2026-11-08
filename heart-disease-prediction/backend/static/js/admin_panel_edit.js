async function loadAndBind() {
  if (!predId) return;
  const res = await fetch('/admin/predictions/' + predId);
  if (!res.ok) return alert('Failed to load');
  const data = await res.json();
  document.getElementById('prediction').value = data.prediction;
  document.getElementById('confidence').value = data.confidence;
  document.getElementById('edit-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = { prediction: document.getElementById('prediction').value, confidence: document.getElementById('confidence').value };
    const r = await fetch('/admin/predictions/' + predId, { method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body) });
    if (r.ok) { alert('Saved'); window.location = '/admin'; } else { alert('Save failed'); }
  });
}
window.addEventListener('load', loadAndBind);
