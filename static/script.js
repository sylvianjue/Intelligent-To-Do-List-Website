// ==========================================================
// Theme toggle (light / dark), remembered in localStorage
// ==========================================================
const THEME_KEY = "todo-app-theme";
const themeToggleBtn = document.getElementById("theme-toggle");

function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    themeToggleBtn.textContent = theme === "dark" ? "☀️" : "🌙";
}
//initialize the theme
function initTheme() {
    const saved = localStorage.getItem(THEME_KEY);
    if (saved) {
        applyTheme(saved);
        return;
    }
    const systemDark = window.matchMedia &&
        window.matchMedia("(prefers-color-scheme: dark)").matches;
    applyTheme(systemDark ? "dark" : "light");
}

themeToggleBtn.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    applyTheme(next);
    localStorage.setItem(THEME_KEY, next);
});

initTheme();

// ==========================================================
// Task rows — add / remove
// ==========================================================
const taskRowsContainer = document.getElementById("task-rows");
const taskRowTemplate = document.getElementById("task-row-template");
const addTaskBtn = document.getElementById("add-task-btn");
const prioritizeBtn = document.getElementById("prioritize-btn");
const formMessage = document.getElementById("form-message");

const resultsSection = document.getElementById("results");
const resultHero = document.getElementById("result-hero");
const resultList = document.getElementById("result-list");

function addTaskRow(initialValue = "") {
    const fragment = taskRowTemplate.content.cloneNode(true);
    const row = fragment.querySelector(".task-row");
    const input = fragment.querySelector(".task-input");
    const removeBtn = fragment.querySelector(".remove-btn");

    input.value = initialValue;
    removeBtn.addEventListener("click", () => {
        row.remove();
        updateRemoveButtons();
    });

    taskRowsContainer.appendChild(fragment);
    updateRemoveButtons();
}

function updateRemoveButtons() {
    const rows = taskRowsContainer.querySelectorAll(".task-row");
    rows.forEach((row) => {
        const btn = row.querySelector(".remove-btn");
        btn.disabled = rows.length <= 1;
    });
}

addTaskBtn.addEventListener("click", () => addTaskRow());

// Start with 3 empty rows
addTaskRow();
addTaskRow();
addTaskRow();

// ==========================================================
// Prioritize — call the backend API
// ==========================================================
function showMessage(text) {
    formMessage.textContent = text;
    formMessage.hidden = !text;
}

function collectTasks() {
    const inputs = taskRowsContainer.querySelectorAll(".task-input");
    return Array.from(inputs)
        .map((el) => el.value.trim())
        .filter((val) => val.length > 0);
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

function renderResults(results) {
    resultsSection.hidden = false;

    const best = results[0];
    resultHero.innerHTML = `
        <div class="eyebrow">AI Recommendation &middot; Start With</div>
        <div class="headline">${escapeHtml(best.Task)}</div>
    `;

    resultList.innerHTML = results.map((t, i) => {
        const priorityLabel = String(t.Priority || "Medium");
        const pClass = "priority-" +
            (priorityLabel.charAt(0).toUpperCase() + priorityLabel.slice(1).toLowerCase());

        return `
            <div class="task-card">
              <div class="task-rank">${i + 1}</div>
              <div class="task-main">
                <div class="task-name">${escapeHtml(t.Task)}</div>
                <div class="task-meta">
                  <span>${escapeHtml(String(t.Category))}</span>
                  <span>&middot;</span>
                  <span>${escapeHtml(String(t.Deadline))}</span>
                  <span>&middot;</span>
                  <span>Urgency ${t.Urgency}/5</span>
                  <span>&middot;</span>
                  <span>Importance ${t.Importance}/5</span>
                </div>
              </div>
              <div class="priority-pill ${pClass}">${escapeHtml(priorityLabel)}</div>
            </div>
        `;
    }).join("");
}

async function handlePrioritize() {
    const tasks = collectTasks();
    showMessage("");

    if (tasks.length === 0) {
        showMessage("Please enter at least one task.");
        resultsSection.hidden = true;
        return;
    }

    prioritizeBtn.disabled = true;
    const originalLabel = prioritizeBtn.textContent;
    prioritizeBtn.textContent = "Analyzing...";

    try {
        const response = await fetch("/api/prioritize", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ tasks }),
        });

        const data = await response.json();

        if (!response.ok) {
            showMessage(data.error || "Something went wrong. Please try again.");
            resultsSection.hidden = true;
            return;
        }

        renderResults(data.results);
    } catch (err) {
        showMessage("Could not reach the server. Please try again.");
        resultsSection.hidden = true;
    } finally {
        prioritizeBtn.disabled = false;
        prioritizeBtn.textContent = originalLabel;
    }
}

prioritizeBtn.addEventListener("click", handlePrioritize);
