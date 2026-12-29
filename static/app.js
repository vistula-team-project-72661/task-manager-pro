// ===== Helpers =====
let token = localStorage.getItem("token");   // saved after login
let projects = [];
let selectedProjectId = null;                 // null = tasks from all projects
let editingTaskId = null;                     // null = adding a new task

const $ = (id) => document.getElementById(id);

const STATUS_LABELS = { todo: "To do", in_progress: "In progress", done: "Done" };

// Every request to the backend goes through this function.
// It adds the login token and turns errors into exceptions.
async function api(method, url, body) {
  const options = { method: method, headers: {} };
  if (token) options.headers["Authorization"] = "Bearer " + token;
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const response = await fetch(url, options);
  if (response.status === 401 && token) {
    logoutLocally();   // token expired or invalid
    throw new Error("Please log in again");
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(errorText(response.status, data));
  }
  return response.status === 204 ? null : response.json();
}

// FastAPI returns validation errors as a list - make them readable
function errorText(status, data) {
  if (Array.isArray(data.detail)) {
    return data.detail.map((e) => e.loc[e.loc.length - 1] + ": " + e.msg).join("; ");
  }
  return data.detail || "Error " + status;
}

function cell(text, className) {
  const td = document.createElement("td");
  td.textContent = text;            // textContent = safe, no HTML injection
  if (className) td.className = className;
  return td;
}

function button(text, className, onClick) {
  const b = document.createElement("button");
  b.textContent = text;
  b.className = className;
  b.addEventListener("click", onClick);
  return b;
}

// ===== Login / logout =====
async function authenticate(path) {
  $("loginError").textContent = "";
  try {
    const data = await api("POST", path, {
      username: $("username").value.trim(),
      password: $("password").value,
    });
    token = data.token;
    localStorage.setItem("token", token);
    showApp(data.username);
  } catch (error) {
    $("loginError").textContent = error.message;
  }
}

$("loginForm").addEventListener("submit", (event) => {
  event.preventDefault();
  authenticate("/api/auth/login");
});

$("registerBtn").addEventListener("click", () => {
  if ($("loginForm").reportValidity()) authenticate("/api/auth/register");
});

$("logoutBtn").addEventListener("click", async () => {
  try { await api("POST", "/api/auth/logout"); } catch (e) { /* already logged out */ }
  logoutLocally();
});

function logoutLocally() {
  token = null;
  localStorage.removeItem("token");
  $("appScreen").hidden = true;
  $("userBox").hidden = true;
  $("loginScreen").hidden = false;
}

async function showApp(username) {
  $("userName").textContent = username;
  $("loginScreen").hidden = true;
  $("appScreen").hidden = false;
  $("userBox").hidden = false;
  await loadProjects();
  await loadTasks();
}

// ===== Projects =====
async function loadProjects() {
  projects = await api("GET", "/api/projects");
  const list = $("projectList");
  list.innerHTML = "";

  const all = document.createElement("li");
  all.textContent = "All projects";
  all.className = selectedProjectId === null ? "active" : "";
  all.addEventListener("click", () => selectProject(null));
  list.appendChild(all);

  for (const project of projects) {
    const li = document.createElement("li");
    li.className = project.id === selectedProjectId ? "active" : "";
    const name = document.createElement("span");
    name.textContent = project.name + " (" + project.task_count + ")";
    name.addEventListener("click", () => selectProject(project.id));
    li.appendChild(name);
    li.appendChild(button("✕", "icon", () => deleteProject(project)));
    list.appendChild(li);
  }

  // project list in the task form
  const select = $("taskProject");
  const previous = select.value;
  select.innerHTML = "";
  for (const project of projects) {
    const option = document.createElement("option");
    option.value = project.id;
    option.textContent = project.name;
    select.appendChild(option);
  }
  if (selectedProjectId !== null) select.value = selectedProjectId;
  else if (previous) select.value = previous;
}

async function selectProject(id) {
  selectedProjectId = id;
  await loadProjects();
  await loadTasks();
}

$("projectForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("POST", "/api/projects", { name: $("projectName").value.trim(), description: "" });
    $("projectName").value = "";
    await loadProjects();
    await loadTasks();
  } catch (error) {
    alert(error.message);
  }
});

async function deleteProject(project) {
  if (!confirm('Delete project "' + project.name + '" and all its tasks?')) return;
  await api("DELETE", "/api/projects/" + project.id);
  if (selectedProjectId === project.id) selectedProjectId = null;
  await loadProjects();
  await loadTasks();
}

// ===== Tasks =====
async function loadTasks() {
  const params = new URLSearchParams();
  if (selectedProjectId !== null) params.set("project_id", selectedProjectId);
  if ($("filterStatus").value) params.set("status", $("filterStatus").value);
  if ($("filterPriority").value) params.set("priority", $("filterPriority").value);
  if ($("filterSearch").value.trim()) params.set("search", $("filterSearch").value.trim());
  params.set("sort", $("sortBy").value);

  const tasks = await api("GET", "/api/tasks?" + params.toString());
  const table = $("taskTable");
  table.innerHTML = "";
  const today = new Date().toISOString().slice(0, 10);

  for (const task of tasks) {
    const tr = document.createElement("tr");
    if (task.status === "done") tr.className = "done";

    tr.appendChild(cell(task.title));
    tr.appendChild(cell(task.project_name));
    tr.appendChild(cell(task.priority, "priority " + task.priority));

    const overdue = task.due_date && task.due_date < today && task.status !== "done";
    tr.appendChild(cell(task.due_date ? task.due_date + (overdue ? " (overdue)" : "") : "-",
                        overdue ? "overdue" : ""));

    // status can be changed directly in the table (PATCH request)
    const statusCell = document.createElement("td");
    const statusSelect = document.createElement("select");
    for (const [value, label] of Object.entries(STATUS_LABELS)) {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = label;
      statusSelect.appendChild(option);
    }
    statusSelect.value = task.status;
    statusSelect.addEventListener("change", async () => {
      await api("PATCH", "/api/tasks/" + task.id + "/status", { status: statusSelect.value });
      await loadProjects();
      await loadTasks();
    });
    statusCell.appendChild(statusSelect);
    tr.appendChild(statusCell);

    const actions = document.createElement("td");
    actions.append(
      button("Edit", "secondary", () => startEditTask(task)),
      " ",
      button("Delete", "danger", () => deleteTask(task)),
    );
    tr.appendChild(actions);
    table.appendChild(tr);
  }

  $("noTasks").hidden = tasks.length > 0;
  const project = projects.find((p) => p.id === selectedProjectId);
  $("filterInfo").textContent = (project ? "in " + project.name : "in all projects") + " – " + tasks.length;
  document.dispatchEvent(new Event("tasks-changed"));   // other parts of the page can refresh
}

for (const id of ["filterStatus", "filterPriority", "sortBy"]) {
  $(id).addEventListener("change", loadTasks);
}
$("filterSearch").addEventListener("input", loadTasks);

function startEditTask(task) {
  editingTaskId = task.id;
  $("taskTitle").value = task.title;
  $("taskProject").value = task.project_id;
  $("taskPriority").value = task.priority;
  $("taskStatus").value = task.status;
  $("taskDue").value = task.due_date || "";
  $("taskDescription").value = task.description;
  $("taskFormTitle").textContent = "Edit task #" + task.id;
  $("taskSaveBtn").textContent = "Save";
  $("taskCancelBtn").hidden = false;
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function resetTaskForm() {
  editingTaskId = null;
  $("taskForm").reset();
  $("taskError").textContent = "";
  $("taskFormTitle").textContent = "Add task";
  $("taskSaveBtn").textContent = "Add task";
  $("taskCancelBtn").hidden = true;
  if (selectedProjectId !== null) $("taskProject").value = selectedProjectId;
}

$("taskCancelBtn").addEventListener("click", resetTaskForm);

$("taskForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const task = {
    project_id: Number($("taskProject").value),
    title: $("taskTitle").value.trim(),
    description: $("taskDescription").value.trim(),
    status: $("taskStatus").value,
    priority: $("taskPriority").value,
    due_date: $("taskDue").value || null,
  };
  try {
    if (editingTaskId === null) await api("POST", "/api/tasks", task);
    else await api("PUT", "/api/tasks/" + editingTaskId, task);
    resetTaskForm();
    await loadProjects();
    await loadTasks();
  } catch (error) {
    $("taskError").textContent = error.message;
  }
});

async function deleteTask(task) {
  if (!confirm('Delete task "' + task.title + '"?')) return;
  await api("DELETE", "/api/tasks/" + task.id);
  await loadProjects();
  await loadTasks();
}

// ===== Start =====
async function start() {
  if (!token) return;               // show login screen
  try {
    const me = await api("GET", "/api/auth/me");
    await showApp(me.username);
  } catch (error) {
    logoutLocally();
  }
}

start();
