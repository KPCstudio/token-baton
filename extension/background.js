chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type === "SYNC_QUOTA") {
    fetch("http://127.0.0.1:19527/sync", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(msg.payload)
    }).catch(() => {});
  }
});
