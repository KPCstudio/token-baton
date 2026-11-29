# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KPCstudio

import json
import os
import sys
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
import webview

APP_NAME = "TokenBaton"
APP_VERSION = "2.0.0"
BRIDGE_PORT = 19527

def get_data_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
        path = os.path.join(base, "TokenBaton")
    elif sys.platform == "darwin":
        path = os.path.expanduser("~/Library/Application Support/TokenBaton")
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
        path = os.path.join(xdg, "token-baton")
    os.makedirs(path, exist_ok=True)
    return path

DATA_FILE = os.path.join(get_data_dir(), "token_baton_v2.json")

class StateManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.data = {"items": [], "history": [], "topmost": True}
        self.load()

    def load(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                pass
        self.data.setdefault("items", [])
        self.data.setdefault("history", [])
        self.data.setdefault("topmost", True)

    def save(self):
        with self.lock:
            try:
                with open(DATA_FILE, "w", encoding="utf-8") as f:
                    json.dump(self.data, f, ensure_ascii=False, indent=2)
            except Exception:
                pass

    def sync_from_browser(self, payload):
        provider = payload.get("provider", "").lower()
        remaining = payload.get("remaining")
        reset_text = payload.get("reset_text", "")
        url = payload.get("url", "")
        now = time.time()

        with self.lock:
            matched = False
            for item in self.data["items"]:
                if item.get("provider", "").lower() == provider or provider in item.get("name", "").lower():
                    if remaining is not None:
                        item["remaining"] = max(0, min(100, float(remaining)))
                    if reset_text:
                        item["reset_text"] = reset_text
                    if url and not item.get("url"):
                        item["url"] = url
                    item["last_sync"] = now
                    matched = True
            if not matched and provider:
                colors = {"claude": "#D97757", "chatgpt": "#10A37F", "gemini": "#3B82F6", "deepseek": "#4F46E5"}
                self.data["items"].append({
                    "id": str(uuid.uuid4())[:8],
                    "name": payload.get("name", provider.capitalize()),
                    "provider": provider,
                    "tier": payload.get("tier", "auto"),
                    "remaining": float(remaining) if remaining is not None else 100.0,
                    "reset_text": reset_text or "已連線",
                    "color": colors.get(provider, "#38BDF8"),
                    "url": url,
                    "last_sync": now,
                })
        self.save()
        return {"status": "ok"}

state = StateManager()

class BridgeHandler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if self.path == "/ping":
            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"app": APP_NAME, "version": APP_VERSION}).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/sync":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8")
            try:
                payload = json.loads(body)
                res = state.sync_from_browser(payload)
                self.send_response(200)
                self._cors()
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(res).encode())
            except Exception as e:
                self.send_response(400)
                self._cors()
                self.end_headers()
                self.wfile.write(str(e).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass

def start_bridge():
    server = HTTPServer(("127.0.0.1", BRIDGE_PORT), BridgeHandler)
    server.serve_forever()

class DesktopAPI:
    def __init__(self):
        self.window = None

    def get_state(self):
        return state.data

    def save_items(self, items):
        state.data["items"] = items
        state.save()
        return True

    def toggle_topmost(self):
        state.data["topmost"] = not state.data.get("topmost", True)
        if self.window:
            self.window.on_top = state.data["topmost"]
        state.save()
        return state.data["topmost"]

    def open_url(self, url):
        if url:
            webbrowser.open(url)

HTML_UI = """<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<style>
  :root {
    --bg: #0B0F19; --card: #131A2A; --border: #1E293B; --text: #F8FAFC;
    --muted: #94A3B8; --accent: #3B82F6; --accent-hover: #2563EB;
    --danger: #EF4444; --warn: #F59E0B; --green: #10B981;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: "Microsoft JhengHei UI", "PingFang TC", system-ui, sans-serif; }
  body { background: var(--bg); color: var(--text); padding: 14px; user-select: none; overflow-x: hidden; }
  header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; padding-bottom: 10px; border-bottom: 1px solid var(--border); }
  .brand { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 15px; }
  .bridge-badge { font-size: 11px; color: var(--green); background: rgba(16,185,129,0.12); padding: 2px 8px; border-radius: 99px; display: flex; align-items: center; gap: 5px; }
  .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--green); box-shadow: 0 0 8px var(--green); }
  .header-actions { display: flex; gap: 6px; }
  button { background: #1E293B; color: var(--text); border: 1px solid #334155; border-radius: 8px; padding: 6px 10px; font-size: 12px; cursor: pointer; transition: 0.15s; }
  button:hover { background: #334155; }
  button.primary { background: var(--accent); border-color: var(--accent); font-weight: 600; }
  button.primary:hover { background: var(--accent-hover); }
  .empty-state { text-align: center; padding: 48px 20px; background: var(--card); border: 1px dashed #334155; border-radius: 14px; margin-top: 20px; }
  .empty-state h3 { font-size: 15px; margin-bottom: 8px; }
  .empty-state p { font-size: 12px; color: var(--muted); margin-bottom: 20px; line-height: 1.5; }
  .big-add { padding: 10px 22px; font-size: 14px; border-radius: 10px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 12px; margin-bottom: 10px; transition: 0.2s; }
  .card.low { border-color: var(--danger); box-shadow: 0 0 12px rgba(239,68,68,0.15); }
  .card-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .card-title { display: flex; align-items: center; gap: 7px; font-weight: 600; font-size: 14px; }
  .badge { font-size: 10px; padding: 2px 6px; border-radius: 5px; background: #1E293B; color: var(--muted); text-transform: uppercase; }
  .badge.live { background: rgba(16,185,129,0.15); color: var(--green); }
  .bar-bg { height: 8px; background: #090D16; border-radius: 99px; overflow: hidden; margin-bottom: 8px; }
  .bar-fill { height: 100%; border-radius: 99px; transition: width 0.3s ease; }
  .card-bottom { display: flex; justify-content: space-between; align-items: center; font-size: 12px; }
  .meta { color: var(--muted); font-size: 11px; }
  .controls { display: flex; gap: 5px; }
  .icon-btn { padding: 3px 7px; font-size: 11px; background: transparent; border-color: transparent; color: var(--muted); }
  .icon-btn:hover { background: #1E293B; color: var(--text); }
  .modal-bg { position: fixed; inset: 0; background: rgba(0,0,0,0.7); display: none; align-items: center; justify-content: center; padding: 16px; z-index: 50; }
  .modal-bg.open { display: flex; }
  .modal { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px; width: 100%; max-width: 360px; }
  .modal h4 { margin-bottom: 12px; font-size: 14px; }
  .field { margin-bottom: 10px; }
  .field label { display: block; font-size: 11px; color: var(--muted); margin-bottom: 4px; }
  .field input, .field select, .field textarea { width: 100%; background: var(--bg); border: 1px solid #334155; color: var(--text); border-radius: 8px; padding: 8px; font-size: 12px; outline: none; }
  .modal-footer { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; }
</style>
</head>
<body>
  <header>
    <div class="brand">
      ⚡ TokenBaton
      <span class="bridge-badge" title="本機橋接埠 19527 已啟動，等待瀏覽器同步"><span class="dot"></span> 橋接就緒</span>
    </div>
    <div class="header-actions">
      <button id="btnTop" onclick="toggleTop()">📌 置頂</button>
      <button class="primary" onclick="openAddModal()">＋</button>
    </div>
  </header>

  <div id="list"></div>

  <!-- 新增視窗 -->
  <div id="addModal" class="modal-bg">
    <div class="modal">
      <h4>新增 AI 服務</h4>
      <div class="field">
        <label>快速範本</label>
        <select id="presetSelect" onchange="applyPreset()">
          <option value="">-- 選擇 AI 服務 --</option>
          <option value="claude">Claude (Pro / Free)</option>
          <option value="chatgpt">ChatGPT (Plus / Free)</option>
          <option value="gemini">Gemini (Pro / Plus / Free)</option>
          <option value="deepseek">DeepSeek</option>
          <option value="minimax">MiniMax</option>
          <option value="custom">自訂服務</option>
        </select>
      </div>
      <div class="field"><label>顯示名稱</label><input id="inName" placeholder="例如：Claude Pro"></div>
      <div class="field"><label>網址（點擊卡片地球開啟）</label><input id="inUrl" placeholder="https://claude.ai"></div>
      <div class="modal-footer">
        <button onclick="closeModals()">取消</button>
        <button class="primary" onclick="saveNewItem()">新增</button>
      </div>
    </div>
  </div>

  <!-- 交棒視窗 -->
  <div id="handoffModal" class="modal-bg">
    <div class="modal">
      <h4>📦 任務交棒 (A → B)</h4>
      <div class="field">
        <label>交棒給哪個 AI？</label>
        <select id="hoTarget"></select>
      </div>
      <div class="field">
        <label>步驟 1：複製摘要指令貼給目前 AI</label>
        <button style="width:100%" onclick="copyExtract()">📋 複製摘要指令</button>
      </div>
      <div class="field">
        <label>步驟 2：貼上摘要，打包交給目標 AI</label>
        <textarea id="hoContext" rows="5" placeholder="貼上剛剛 AI 輸出的進度摘要..."></textarea>
      </div>
      <div class="modal-footer">
        <button onclick="closeModals()">關閉</button>
        <button class="primary" onclick="copyAndOpen()">🚀 複製並開啟目標 AI</button>
      </div>
    </div>
  </div>

<script>
  let items = [];
  let currentHoSource = null;

  const PRESETS = {
    claude: { name: "Claude", provider: "claude", color: "#D97757", url: "https://claude.ai/settings/usage" },
    chatgpt: { name: "ChatGPT", provider: "chatgpt", color: "#10A37F", url: "https://chatgpt.com/" },
    gemini: { name: "Gemini", provider: "gemini", color: "#3B82F6", url: "https://gemini.google.com/" },
    deepseek: { name: "DeepSeek", provider: "deepseek", color: "#4F46E5", url: "https://chat.deepseek.com/" },
    minimax: { name: "MiniMax", provider: "minimax", color: "#EC4899", url: "https://platform.minimax.io/" },
    custom: { name: "My AI", provider: "custom", color: "#38BDF8", url: "" }
  };

  async function syncUI() {
    if (!window.pywebview) return;
    const data = await window.pywebview.api.get_state();
    items = data.items || [];
    document.getElementById("btnTop").className = data.topmost ? "primary" : "";
    render();
  }

  function render() {
    const el = document.getElementById("list");
    if (items.length === 0) {
      el.innerHTML = `
        <div class="empty-state">
          <h3>尚未新增任何 AI 監控</h3>
          <p>點擊下方按鈕手動新增，或安裝瀏覽器腳本後<br>打開 Claude / ChatGPT / Gemini 即可自動同步。</p>
          <button class="primary big-add" onclick="openAddModal()">＋ 新增 AI 服務</button>
        </div>`;
      return;
    }
    const now = Date.now() / 1000;
    el.innerHTML = items.map(it => {
      const pct = Math.round(it.remaining);
      const isLive = it.last_sync && (now - it.last_sync < 120);
      const barColor = pct <= 20 ? "var(--danger)" : (pct <= 40 ? "var(--warn)" : (it.color || "#3B82F6"));
      return `
        <div class="card ${pct <= 20 ? 'low' : ''}">
          <div class="card-top">
            <div class="card-title">
              <span style="width:9px;height:9px;border-radius:50%;background:${it.color || '#38BDF8'}"></span>
              ${it.name}
              <span class="badge ${isLive ? 'live' : ''}">${isLive ? '● 網頁同步中' : '手動'}</span>
            </div>
            <div>
              ${it.url ? `<button class="icon-btn" onclick="openUrl('${it.url}')">🌐</button>` : ''}
              <button class="icon-btn" onclick="resetItem('${it.id}')">↺</button>
              <button class="icon-btn" onclick="delItem('${it.id}')">✕</button>
            </div>
          </div>
          <div class="bar-bg"><div class="bar-fill" style="width:${pct}%;background:${barColor}"></div></div>
          <div class="card-bottom">
            <div><strong>剩餘 ${pct}%</strong> <span class="meta">${it.reset_text || ''}</span></div>
            <div class="controls">
              <button onclick="adj('${it.id}', -5)">-5</button>
              <button onclick="adj('${it.id}', 5)">+5</button>
              <button class="primary" onclick="openHandoff('${it.id}')">📦 交棒</button>
            </div>
          </div>
        </div>`;
    }).join("");
  }

  function openAddModal() { document.getElementById("addModal").classList.add("open"); }
  function closeModals() { document.querySelectorAll(".modal-bg").forEach(m => m.classList.remove("open")); }

  function applyPreset() {
    const p = PRESETS[document.getElementById("presetSelect").value];
    if (!p) return;
    document.getElementById("inName").value = p.name;
    document.getElementById("inUrl").value = p.url;
  }

  async function saveNewItem() {
    const key = document.getElementById("presetSelect").value || "custom";
    const p = PRESETS[key] || PRESETS.custom;
    const name = document.getElementById("inName").value.trim() || p.name;
    items.push({
      id: Math.random().toString(36).slice(2, 10),
      name, provider: p.provider, color: p.color,
      url: document.getElementById("inUrl").value.trim(),
      remaining: 100, reset_text: "", last_sync: 0
    });
    await window.pywebview.api.save_items(items);
    closeModals(); render();
  }

  async function adj(id, delta) {
    const it = items.find(x => x.id === id);
    if (!it) return;
    it.remaining = Math.max(0, Math.min(100, it.remaining + delta));
    await window.pywebview.api.save_items(items);
    render();
  }

  async function resetItem(id) {
    const it = items.find(x => x.id === id);
    if (!it) return;
    it.remaining = 100;
    await window.pywebview.api.save_items(items);
    render();
  }

  async function delItem(id) {
    items = items.filter(x => x.id !== id);
    await window.pywebview.api.save_items(items);
    render();
  }

  async function toggleTop() {
    const top = await window.pywebview.api.toggle_topmost();
    document.getElementById("btnTop").className = top ? "primary" : "";
  }

  function openUrl(u) { window.pywebview.api.open_url(u); }

  function openHandoff(sourceId) {
    currentHoSource = items.find(x => x.id === sourceId);
    const targets = items.filter(x => x.id !== sourceId);
    const sel = document.getElementById("hoTarget");
    sel.innerHTML = (targets.length ? targets : [currentHoSource])
      .map(t => `<option value="${t.id}">${t.name} (剩餘 ${Math.round(t.remaining)}%)</option>`).join("");
    document.getElementById("handoffModal").classList.add("open");
  }

  function copyExtract() {
    const txt = "我目前的額度快用完了，請用結構化 Markdown 完整打包目前進度（1.目標 2.已完成 3.關鍵程式碼 4.已排除的坑 5.下一步），讓我直接交棒給下一個 AI。";
    navigator.clipboard.writeText(txt);
    alert("已複製摘要指令！請貼給目前 AI 執行。");
  }

  function copyAndOpen() {
    const ctx = document.getElementById("hoContext").value.trim();
    if (!ctx) return alert("請先貼上摘要內容！");
    const target = items.find(x => x.id === document.getElementById("hoTarget").value);
    const pkg = `【TokenBaton 任務無縫交接】\nFrom: ${currentHoSource.name} -> To: ${target.name}\n\n${ctx}\n\n請簡短確認理解後，直接從「下一步」開始執行。`;
    navigator.clipboard.writeText(pkg);
    if (target && target.url) openUrl(target.url);
    closeModals();
  }

  window.addEventListener("pywebviewready", () => {
    syncUI();
    setInterval(syncUI, 3000);
  });
</script>
</body>
</html>
"""

if __name__ == "__main__":
    threading.Thread(target=start_bridge, daemon=True).start()
    api = DesktopAPI()
    window = webview.create_window(
        f"{APP_NAME} v{APP_VERSION}",
        html=HTML_UI,
        js_api=api,
        width=400,
        height=620,
        on_top=state.data.get("topmost", True),
        background_color="#0B0F19"
    )
    api.window = window
    webview.start()
