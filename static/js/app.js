async function assignEmp() {
  const hr = document.getElementById('assign-hr').value;
  const emp = document.getElementById('assign-emp').value;
  const res = await fetch('/admin/api/assign', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': (window.CSRF_TOKEN || getCookie('csrf_token')) },
    body: JSON.stringify({ hr_user_id: hr, emp_user_id: emp })
  });
  if (res.ok) {
    showToast('Assigned!', 'success');
    location.reload();
  } else {
    const errorData = await res.json().catch(() => ({}));
    if (!window.handleCSRFError(res, errorData)) {
      showToast('Failed to assign.', 'danger');
    }
  }
}

async function loadHr() {
  const id = document.getElementById('hr-list').value;
  const res = await fetch('/admin/api/hr/' + id);
  const data = await res.json();
  document.getElementById('hr-name').value = data.name || '';
  document.getElementById('hr-contact').value = data.contact || '';
  document.getElementById('hr-salary').value = data.salary || '';
}

async function saveHr() {
  const id = document.getElementById('hr-list').value;
  const body = {
    name: document.getElementById('hr-name').value,
    contact: document.getElementById('hr-contact').value,
    salary: document.getElementById('hr-salary').value
  };
  const res = await fetch('/admin/api/hr/' + id, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': (window.CSRF_TOKEN || getCookie('csrf_token')) },
    body: JSON.stringify(body)
  });
  
  if (res.ok) {
    showToast('HR details updated.', 'success');
  } else {
    const errorData = await res.json().catch(() => ({}));
    if (!window.handleCSRFError(res, errorData)) {
      showToast('Failed to update HR details.', 'danger');
    }
  }
}

async function loadEmployeeForAdmin() {
  const id = document.getElementById('emp-list').value;
  if (!id) return;
  const res = await fetch('/admin/api/employee/' + id);
  const data = await res.json();

  if (data.error) {
    showToast(data.error, 'danger');
    return;
  }

  document.getElementById('view-emp-name').value = data.name || '';
  document.getElementById('view-emp-salary').value = data.salary || '';
  document.getElementById('view-emp-contact').value = data.contact || '';
  document.getElementById('view-emp-aadhar').value = data.aadhar || '';
}
// hr functions
async function loadMyEmployees() {
  const list = document.getElementById('hr-emp-list');
  if (!list) return;
  const res = await fetch('/hr/api/employees');
  const data = await res.json();
  list.innerHTML = '';
  data.forEach(row => {
    const li = document.createElement('li');
    li.className = 'list-group-item d-flex justify-content-between align-items-center';
    li.textContent = row.username + ' (id ' + row.emp_user_id + ')';
    const btn = document.createElement('button');
    btn.className = 'btn btn-sm btn-outline-primary';
    btn.textContent = 'Open';
    btn.onclick = () => openEmployee(row.emp_user_id);
    li.appendChild(btn);
    list.appendChild(li);
  });
}

async function loadOtherEmployees() {
  const list = document.getElementById('hr-other-emp-list');
  if (!list) return;
  const res = await fetch('/hr/api/other_employees');
  const data = await res.json();
  list.innerHTML = '';
  data.forEach(row => {
    const li = document.createElement('li');
    li.className = 'list-group-item d-flex justify-content-between align-items-center';
    li.textContent = row.username + ' (id ' + row.emp_user_id + ')';
    const btn = document.createElement('button');
    btn.className = 'btn btn-sm btn-outline-secondary';
    btn.textContent = 'Open';
    btn.onclick = () => openEmployee(row.emp_user_id);
    li.appendChild(btn);
    list.appendChild(li);
  });
}

let currentEmpId = null;
async function openEmployee(empId) {
  currentEmpId = empId;
  const res = await fetch('/hr/api/employee/' + empId);
  const data = await res.json();

  document.getElementById('emp-name').value = data.name || '';
  document.getElementById('emp-salary').value = data.salary || '';
  document.getElementById('emp-contact').value = data.contact || '';
  document.getElementById('emp-aadhar').value = data.aadhar || '';

  if (data.warning) {
    showToast(data.warning, 'warning');
  }
}
async function saveEmployee(e) {
  e.preventDefault();
  if (!currentEmpId) { alert('Select an employee first'); return; }
  const payload = {
    name: document.getElementById('emp-name').value,
    salary: document.getElementById('emp-salary').value,
    contact: document.getElementById('emp-contact').value,
    aadhar: document.getElementById('emp-aadhar').value,
  };
  const res = await fetch('/hr/api/employee/' + currentEmpId, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': (window.CSRF_TOKEN || getCookie('csrf_token')) },
    body: JSON.stringify(payload)
  });
  if (res.ok) {
    showToast('Saved!', 'success');
  } else {
    const errorData = await res.json().catch(() => ({}));
    if (!window.handleCSRFError(res, errorData)) {
      showToast('Save failed', 'danger');
    }
  }
}
async function loadMyHr() {
  const res = await fetch('/hr/api/me');
  const data = await res.json();
  if (data.error) {
    console.error("Error loading HR details:", data.error);
    return;
  }
  document.getElementById('hr-username').textContent = data.username || '';
  document.getElementById('hr-name').textContent = data.name || '';
  document.getElementById('hr-contact').textContent = data.contact || '';
  document.getElementById('hr-salary').textContent = data.salary || '';
  if (document.getElementById('my-hr-name')) {
    document.getElementById('my-hr-name').value = data.name || '';
    document.getElementById('my-hr-contact').value = data.contact || '';
    document.getElementById('my-hr-salary').value = data.salary || '';
  }
}

async function saveHrDetails(e) {
  e.preventDefault();
  const body = {
    name: document.getElementById('my-hr-name').value,
    contact: document.getElementById('my-hr-contact').value,
    salary: document.getElementById('my-hr-salary').value,
  };
  const res = await fetch('/hr/api/me', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': (window.CSRF_TOKEN || getCookie('csrf_token')) },
    body: JSON.stringify(body)
  });
  if (res.ok) {
    showToast('Saved!', 'success');
    await loadMyHr(); 
  } else {
    const errorData = await res.json().catch(() => ({}));
    if (!window.handleCSRFError(res, errorData)) {
      showToast('Failed to save HR details', 'danger');
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const hrList = document.getElementById('hr-list');
  if (hrList) {
    hrList.onchange = loadHr;
    loadHr();
  }
  const empList = document.getElementById('emp-list');
  if (empList) {
    empList.onchange = loadEmployeeForAdmin;
    loadEmployeeForAdmin();
  }

  loadMyEmployees();
  loadOtherEmployees();
  loadMyHr();
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach((a) => {
    setTimeout(() => {
      a.classList.remove('show');
      a.classList.add('hide');
      a.style.opacity = '0';
    }, 4000);
  });

  const themeToggle = document.getElementById('theme-toggle');
  const applyTheme = (theme) => {
    if (!theme) return;
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('theme', theme);
  };
  applyTheme(localStorage.getItem('theme') || 'light');
  if (themeToggle) {
    themeToggle.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme') || 'light';
      applyTheme(current === 'dark' ? 'light' : 'dark');
    });
  }

  window.showToast = (message, type = 'primary') => {
    const container = document.getElementById('toast-container');
    if (!container) return alert(message);
    const id = 't' + Date.now();
    const toast = document.createElement('div');
    toast.className = 'toast align-items-center text-bg-' + type + ' border-0';
    toast.id = id;
    toast.setAttribute('role', 'status');
    toast.setAttribute('aria-live', 'polite');
    toast.setAttribute('aria-atomic', 'true');
    toast.innerHTML = '<div class="d-flex"><div class="toast-body">' + message + '</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>';
    container.appendChild(toast);
    const bsToast = new bootstrap.Toast(toast, { delay: 3000 });
    bsToast.show();
    toast.addEventListener('hidden.bs.toast', () => toast.remove());
  };
  const setupTableTools = (tableId, searchInputId, exportBtnId) => {
    const table = document.getElementById(tableId);
    if (!table) return;
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    const search = document.getElementById(searchInputId);
    const exportBtn = document.getElementById(exportBtnId);

    if (search) {
      search.addEventListener('input', () => {
        const q = search.value.toLowerCase();
        rows.forEach((tr) => {
          const text = tr.innerText.toLowerCase();
          tr.style.display = text.includes(q) ? '' : 'none';
        });
      });
    }
  };

  setupTableTools('table-admins', 'search-admins', 'export-admins');
  setupTableTools('table-hrs', 'search-hrs', 'export-hrs');
  setupTableTools('table-emps', 'search-emps', 'export-emps');
});

function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
}

