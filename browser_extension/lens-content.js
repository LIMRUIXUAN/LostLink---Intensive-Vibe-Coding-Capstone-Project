function dataUrlToFile(dataUrl) {
  const [header, encoded] = dataUrl.split(",");
  const mime = header.match(/data:(.*?);/)?.[1] || "image/jpeg";
  const bytes = Uint8Array.from(atob(encoded), (character) => character.charCodeAt(0));
  return new File([bytes], "lostlink-found-item.jpg", { type: mime });
}

function readVisibleBundle() {
  const sourceUrls = [...document.querySelectorAll("a[href]")].map((anchor) => anchor.href).filter((url) => /^https?:\/\//.test(url) && !/google\.com|lens\.google.com/i.test(url)).slice(0, 12);
  const visibleText = (document.body?.innerText || "").replace(/\s+/g, " ").trim().slice(0, 6000);
  return { status: visibleText ? "EXTRACTED" : "UNAVAILABLE", fields: {}, visible_text: visibleText, source_urls: sourceUrls };
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type !== "UPLOAD_IMAGE") return false;
  const input = document.querySelector('input[type="file"]') || document.querySelector('input[accept*="image"]');
  if (!input || typeof message.imageDataUrl !== "string") { chrome.runtime.sendMessage({ type: "LENS_BUNDLE", bundle: { status: "UNAVAILABLE", fields: {}, source_urls: [] } }); sendResponse({ ok: false }); return true; }
  try { const transfer = new DataTransfer(); transfer.items.add(dataUrlToFile(message.imageDataUrl)); input.files = transfer.files; input.dispatchEvent(new Event("input", { bubbles: true })); input.dispatchEvent(new Event("change", { bubbles: true })); window.setTimeout(() => chrome.runtime.sendMessage({ type: "LENS_BUNDLE", bundle: readVisibleBundle() }), 6000); sendResponse({ ok: true }); } catch { chrome.runtime.sendMessage({ type: "LENS_BUNDLE", bundle: { status: "UNAVAILABLE", fields: {}, source_urls: [] } }); sendResponse({ ok: false }); }
  return true;
});
