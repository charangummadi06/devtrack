document.querySelectorAll('.bar i').forEach(b => requestAnimationFrame(() => b.style.width = b.dataset.w + '%'));
document.querySelectorAll('form[data-confirm]').forEach(f => f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));
document.querySelectorAll('select[data-autosubmit]').forEach(s => s.addEventListener('change', () => s.form.submit()));
const prog = document.getElementById('prog'); if (prog) prog.addEventListener('input', () => document.getElementById('pv').textContent = prog.value);
const mb = document.getElementById('menuBtn'); if (mb) mb.addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
