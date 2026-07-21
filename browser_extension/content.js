const BUTTON_ID = "lostlink-lens-bridge";

function readStaffTask() {
  const task = document.querySelector("[data-lostlink-lens-task]");
  if (!task) return { error: "NO_STAFF_TASK" };
  const taskId = task.getAttribute("data-task-id") || "";
  const token = task.getAttribute("data-task-token") || "";
  const imageUrl = task.getAttribute("data-image-url") || "";
  if (!taskId || !token || !imageUrl) return { error: "INCOMPLETE_STAFF_TASK" };
  return { taskId, token, imageUrl: new URL(imageUrl, window.location.origin).toString(), origin: window.location.origin };
}

function createButton() {
  if (document.getElementById(BUTTON_ID)) return;
  const button = document.createElement("button");
  button.id = BUTTON_ID;
  button.type = "button";
  button.textContent = "Open Lens safely";
  Object.assign(button.style, {
    position: "fixed", right: "18px", bottom: "18px", zIndex: "2147483647", padding: "12px 16px",
    border: "1px solid #b8d5f4", borderRadius: "999px", background: "#1f74e8", color: "white",
    font: "800 14px system-ui", boxShadow: "0 8px 24px rgba(16,36,76,.18)"
  });
  button.addEventListener("click", () => {
    const task = readStaffTask();
    if (task.error) {
      button.textContent = "Select a Lens task first";
      window.setTimeout(() => { button.textContent = "Open Lens safely"; }, 2600);
      return;
    }
    button.disabled = true;
    button.textContent = "Opening Lens...";
    chrome.runtime.sendMessage({ type: "START_LENS_TASK", task }, (response) => {
      button.disabled = false;
      button.textContent = response?.ok ? "Lens task started" : (response?.error || "Lens unavailable");
      window.setTimeout(() => { button.textContent = "Open Lens safely"; }, 3600);
    });
  });
  document.body.appendChild(button);
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", createButton, { once: true });
else createButton();
