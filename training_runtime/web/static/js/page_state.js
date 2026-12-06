const SELF_MANAGE_PAGE_STATE_ID = `page_${Date.now()}_${Math.random().toString(36).slice(2)}`;

function sendSelfManagePageState(isOpen) {
  const payload = JSON.stringify({
    page_id: SELF_MANAGE_PAGE_STATE_ID,
    is_open: isOpen,
  });

  if (!isOpen && navigator.sendBeacon) {
    navigator.sendBeacon("/page-state", new Blob([payload], { type: "application/json" }));
    return;
  }

  fetch("/page-state", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: payload,
    keepalive: true,
  }).catch((err) => console.warn("Could not update page state", err));
}

function startSelfManagePageStateHeartbeat() {
  sendSelfManagePageState(true);
  setInterval(() => sendSelfManagePageState(true), 10000);
  window.addEventListener("pagehide", () => sendSelfManagePageState(false));
  window.addEventListener("beforeunload", () => sendSelfManagePageState(false));
}

document.addEventListener("DOMContentLoaded", startSelfManagePageStateHeartbeat);
