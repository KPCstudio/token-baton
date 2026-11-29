let items = [];

function render() {
  const el = document.getElementById("list");
  if (!items.length) {
    el.innerHTML = `<div class="empty">尚無監控項目，請點右上角「＋ 新增」</div>`;
    return;
  }
  el.innerHTML = items.map((it, idx) => `
    <div class="card">
      <div style="display:flex;justify-content:space-between;">
        <strong>${it.name}</strong>
        <span>${it.remaining}% <button data-del="${idx}" style="padding:1px 6px;">✕</button></span>
      </div>
      <div class="bar"><div class="fill" style="width:${it.remaining}%"></div></div>
      <div style="display:flex;gap:6px;">
        <button data-adj="${idx}" data-val="-10">-10%</button>
        <button data-adj="${idx}" data-val="10">+10%</button>
        <button data-reset="${idx}">重設</button>
      </div>
    </div>`).join("");

  el.querySelectorAll("[data-del]").forEach(b => b.onclick = () => { items.splice(b.dataset.del, 1); save(); });
  el.querySelectorAll("[data-adj]").forEach(b => b.onclick = () => {
    const it = items[b.dataset.adj];
    it.remaining = Math.max(0, Math.min(100, it.remaining + Number(b.dataset.val)));
    save();
  });
  el.querySelectorAll("[data-reset]").forEach(b => b.onclick = () => { items[b.dataset.reset].remaining = 100; save(); });
}

function save() {
  chrome.storage.local.set({ tb_items: items }, render);
}

document.getElementById("btnAdd").onclick = () => {
  const name = prompt("輸入 AI 服務名稱（例如 Claude Pro、ChatGPT Plus）：");
  if (name) { items.push({ name, remaining: 100 }); save(); }
};

async function injectToActiveTab(text) {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab) return;
  chrome.tabs.sendMessage(tab.id, { type: "INJECT_PROMPT", text }, res => {
    if (!res || !res.ok) alert("請先切換到 Claude / ChatGPT / Gemini 對話分頁！");
  });
}

document.getElementById("btnInjectExtract").onclick = () => {
  injectToActiveTab("我目前的額度快用完了，請用結構化 Markdown 完整打包目前進度（1.目標 2.已完成 3.關鍵程式碼 4.已排除的坑 5.下一步），讓我直接交棒給下一個 AI。");
};

document.getElementById("btnInjectHandoff").onclick = () => {
  const txt = document.getElementById("hoText").value.trim();
  if (!txt) return alert("請先貼上摘要！");
  injectToActiveTab(`【TokenBaton 任務無縫交接】\n\n${txt}\n\n請簡短確認理解後，直接從「下一步」開始執行。`);
};

chrome.storage.local.get(["tb_items"], res => {
  items = res.tb_items || [];
  render();
});
