async function loadPredictions() {
  const res = await fetch('/admin/predictions');
  if (!res.ok) {
    document.getElementById('predictions-table').innerText = 'Failed to load predictions.';
    return;
  }
  const data = await res.json();
  let html = '<table class="table table-striped"><thead><tr><th>ID</th><th>User</th><th>Prediction</th><th>Confidence</th><th>Created</th><th>Actions</th></tr></thead><tbody>';
  for (const r of data) {
    html += `<tr><td>${r.id}</td><td>${r.user_id}</td><td>${r.prediction}</td><td>${r.confidence}</td><td>${r.created_at}</td><td>`+
            `<a class="btn btn-sm btn-primary me-1" href="/admin/predictions/${r.id}/edit">Edit</a>`+
            `<button class="btn btn-sm btn-danger" onclick="deletePred(${r.id})">Delete</button>`+
            `</td></tr>`;
  }
  html += '</tbody></table>';
  document.getElementById('predictions-table').innerHTML = html;
}

async function deletePred(id) {
  if (!confirm('Delete prediction #' + id + '?')) return;
  const res = await fetch('/admin/predictions/' + id, { method: 'DELETE' });
  if (res.ok) loadPredictions(); else alert('Delete failed');
}

async function loadStats() {
  const res = await fetch('/admin/stats');
  if (!res.ok) {
    document.getElementById('admin-stats').innerText = 'Failed to load stats.';
    return;
  }
  const s = await res.json();
  document.getElementById('admin-stats').innerHTML = `
    <div class="row">
      <div class="col-md-4"><div class="card p-2">Total users: <strong>${s.total_users}</strong></div></div>
      <div class="col-md-4"><div class="card p-2">Users logged in: <strong>${s.users_with_logins}</strong></div></div>
      <div class="col-md-4"><div class="card p-2">Total logins: <strong>${s.total_logins}</strong></div></div>
    </div>
  `;
}

window.addEventListener('load', () => { loadStats(); loadPredictions(); });
