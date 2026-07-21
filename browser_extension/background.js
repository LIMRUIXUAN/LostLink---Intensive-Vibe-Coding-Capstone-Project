const activeTasks = new Map();

function isUuid(value) {
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);
}

function allowedLostLinkOrigin(origin) {
  return origin === "http://localhost:3000" || /^https:\/\/([a-z0-9-]+\.)*lostlink\.edu$/i.test(origin);
}

async function blobToDataUrl(blob) {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return `data:${blob.type || "image/jpeg"};base64,${btoa(binary)}`;
}

async function startTask(sender, task) {
  const origin = new URL(task.imageUrl).origin;
  if (!allowedLostLinkOrigin(origin) || sender.origin !== origin) throw new Error("Task must start from an authorized LostLink page.");
  if (!isUuid(task.taskId) || typeof task.token !== "string" || task.token.length < 20) throw new Error("Short-lived Lens task token is missing or malformed.");
  const imageUrl = new URL(task.imageUrl);
  if (imageUrl.origin !== origin) throw new Error("The Lens bridge only downloads the selected LostLink image.");
  const response = await fetch(imageUrl.toString(), { credentials: "include" });
  if (!response.ok) throw new Error("Selected staff image could not be downloaded.");
  const imageDataUrl = await blobToDataUrl(await response.blob());
  const tab = await chrome.tabs.create({ url: "https://lens.google.com/", active: true });
  activeTasks.set(tab.id, { taskId: task.taskId, token: task.token, origin, imageDataUrl });
  return { ok: true };
}

async function sendImageToLens(tabId) {
  const task = activeTasks.get(tabId);
  if (!task) return;
  try {
    await chrome.tabs.sendMessage(tabId, { type: "UPLOAD_IMAGE", imageDataUrl: task.imageDataUrl });
  } catch {
    await finishTask(tabId, { status: "UNAVAILABLE", fields: {}, source_urls: [] });
  }
}

async function finishTask(tabId, bundle) {
  const task = activeTasks.get(tabId);
  if (!task) return;
  activeTasks.delete(tabId);
  const response = await fetch(`${task.origin}/api/staff/lens/results?task_id=${encodeURIComponent(task.taskId)}`, {
    method: "POST",
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      "X-LostLink-Task-Token": task.token,
      "X-User-Id": "demo-staff",
      "X-User-Role": "staff"
    },
    body: JSON.stringify({
      status: bundle.status === "UNAVAILABLE" ? "UNAVAILABLE" : undefined,
      fields: bundle.fields || {},
      source_urls: Array.isArray(bundle.source_urls) ? bundle.source_urls : []
    })
  });
  if (!response.ok) console.warn("LostLink Lens result was rejected safely", response.status);
  try { await chrome.tabs.remove(tabId); } catch { /* the staff may have closed the tab */ }
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message?.type === "START_LENS_TASK") {
    startTask(sender, message.task).then(sendResponse).catch((error) => sendResponse({ ok: false, error: error.message }));
    return true;
  }
  if (message?.type === "LENS_BUNDLE" && sender.tab?.id) {
    finishTask(sender.tab.id, message.bundle || { status: "UNAVAILABLE", fields: {}, source_urls: [] });
    sendResponse({ ok: true });
    return true;
  }
  return false;
});

chrome.tabs.onUpdated.addListener((tabId, changeInfo) => {
  if (changeInfo.status === "complete" && activeTasks.has(tabId)) window.setTimeout(() => { void sendImageToLens(tabId); }, 1200);
});

chrome.tabs.onRemoved.addListener((tabId) => { activeTasks.delete(tabId); });
