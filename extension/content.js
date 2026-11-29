chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "INJECT_PROMPT") {
    const selectors = [
      'div.ProseMirror[contenteditable="true"]', // Claude
      '#prompt-textarea',                        // ChatGPT
      'rich-textarea div[contenteditable="true"]', // Gemini
      'textarea'
    ];
    let el = null;
    for (const s of selectors) {
      el = document.querySelector(s);
      if (el) break;
    }
    if (!el) return sendResponse({ ok: false, error: "找不到輸入框" });

    el.focus();
    if (el.tagName === "TEXTAREA") {
      el.value = msg.text;
      el.dispatchEvent(new Event("input", { bubbles: true }));
    } else {
      document.execCommand("insertText", false, msg.text);
    }
    sendResponse({ ok: true });
  }
});
