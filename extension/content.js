// 1. 接收側邊欄指令：一鍵注入提示詞到輸入框
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "INJECT_PROMPT") {
    const selectors = [
      'div.ProseMirror[contenteditable="true"]',
      '#prompt-textarea',
      'rich-textarea div[contenteditable="true"]',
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

// 2. 自動掃描頁面所有用量百分比（取最接近上限的值）並同步給桌面版
function scanAndSync() {
  const h = location.hostname;
  let provider = "", name = "";
  if (h.includes("claude.ai")) { provider = "claude"; name = "Claude"; }
  else if (h.includes("chatgpt.com")) { provider = "chatgpt"; name = "ChatGPT"; }
  else if (h.includes("gemini.google.com")) { provider = "gemini"; name = "Gemini"; }
  else return;

  const text = document.body.innerText || "";
  let remaining = null;
  let resetText = "線上監控中";

  // 掃描所有「已使用 X%」，取最高用量（例如同時有 2% 與 91%，會取 91% -> 剩餘 9%）
  const usedMatches = [...text.matchAll(/(?:已使用|used)[^\d]{0,10}(\d{1,3})%/gi)];
  const remMatches = [...text.matchAll(/(?:剩餘|remaining|left)[^\d]{0,10}(\d{1,3})%/gi)];

  if (usedMatches.length > 0) {
    const maxUsed = Math.max(...usedMatches.map(m => parseInt(m[1], 10)));
    remaining = Math.max(0, 100 - maxUsed);
  } else if (remMatches.length > 0) {
    remaining = Math.min(...remMatches.map(m => parseInt(m[1], 10)));
  }

  const resetMatch = text.match(/(?:星期.|於\s*)?(?:上午|下午)?\d{1,2}:\d{2}\s*重設|reset[^\n]{0,20}/i);
  if (resetMatch) resetText = resetMatch[0].trim();

  chrome.runtime.sendMessage({
    type: "SYNC_QUOTA",
    payload: { provider, name, remaining, reset_text: resetText, url: location.href }
  });
}

setTimeout(scanAndSync, 2000);
setInterval(scanAndSync, 10000);
