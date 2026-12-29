// Statistics panel. app.js fires "tasks-changed" every time the task list is reloaded.
async function loadStats() {
  const stats = await api("GET", "/api/stats");

  $("statTotal").textContent = stats.total;
  $("statTodo").textContent = stats.by_status.todo;
  $("statInProgress").textContent = stats.by_status.in_progress;
  $("statDone").textContent = stats.by_status.done + " (" + stats.done_percent + "%)";
  $("statOverdue").textContent = stats.overdue;

  const list = $("projectProgress");
  list.innerHTML = "";
  for (const project of stats.projects) {
    const row = document.createElement("div");
    row.className = "progress-row";

    const label = document.createElement("span");
    label.textContent = project.name + ": " + project.done + "/" + project.total;

    const bar = document.createElement("div");
    bar.className = "bar";
    const fill = document.createElement("div");
    fill.className = "fill";
    fill.style.width = project.percent + "%";
    bar.appendChild(fill);

    row.append(label, bar);
    list.appendChild(row);
  }
}

document.addEventListener("tasks-changed", () => {
  loadStats().catch(() => {});
});
