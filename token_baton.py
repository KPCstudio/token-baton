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
APP_VERSION = "2.1.0"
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
                colors = {"claude": "#38BDF8", "chatgpt": "#22D3EE", "gemini": "#60A5FA", "deepseek": "#818CF8"}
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
    --bg: #030712;
    --panel: rgba(7, 19, 36, 0.92);
    --panel-hi: rgba(10, 29, 54, 0.96);
    --neon: #38BDF8;
    --neon-bright: #7DD3FC;
    --neon-dim: rgba(56, 189, 248, 0.22);
    --text: #E0F2FE;
    --muted: #6495B8;
    --danger: #FF3B6B;
    --warn: #FBBF24;
    --green: #00F5D4;
    --mono: "Consolas", "Fira Code", "Microsoft JhengHei UI", monospace;
    --hud-clip: polygon(10px 0, calc(100% - 10px) 0, 100% 10px, 100% calc(100% - 10px), calc(100% - 10px) 100%, 10px 100%, 0 calc(100% - 10px), 0 10px);
  }
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: var(--mono); }
  body {
    background-color: var(--bg);
    background-image:
      radial-gradient(rgba(56, 189, 248, 0.16) 1px, transparent 1px),
      linear-gradient(180deg, rgba(2, 12, 27, 0.96) 0%, rgba(3, 7, 18, 1) 100%);
    background-size: 8px 8px, 100% 100%;
    color: var(--text);
    padding: 12px;
    user-select: none;
    overflow-x: hidden;
  }
  .hud-frame {
    position: relative;
    background: var(--panel);
    border: 1px solid rgba(56, 189, 248, 0.45);
    box-shadow: inset 0 0 18px rgba(56, 189, 248, 0.12), 0 0 14px rgba(14, 165, 233, 0.16);
    clip-path: var(--hud-clip);
  }
  header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 12px;
    margin-bottom: 12px;
  }
  .brand-wrap { display: flex; flex-direction: column; gap: 3px; }
  .brand {
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 1.5px;
    color: var(--neon-bright);
    text-shadow: 0 0 8px rgba(56, 189, 248, 0.65);
  }
  .bridge-badge {
    font-size: 10px;
    color: var(--green);
    letter-spacing: 0.8px;
    display: inline-flex;
    align-items: center;
    gap: 5px;
  }
  .dot {
    width: 6px; height: 6px;
    background: var(--green);
    box-shadow: 0 0 8px var(--green);
    transform: rotate(45deg);
  }
  .header-actions { display: flex; gap: 6px; }
  button {
    background: rgba(8, 25, 48, 0.9);
    color: var(--neon-bright);
    border: 1px solid rgba(56, 189, 248, 0.45);
    padding: 5px 9px;
    font-size: 11px;
    letter-spacing: 0.5px;
    cursor: pointer;
    transition: 0.15s;
  }
  button:hover {
    background: rgba(56, 189, 248, 0.2);
    border-color: var(--neon-bright);
    box-shadow: 0 0 8px rgba(56, 189, 248, 0.35);
  }
  button.primary {
    background: rgba(14, 165, 233, 0.28);
    border-color: var(--neon);
    color: #FFFFFF;
    font-weight: 700;
  }
  button.primary:hover {
    background: rgba(56, 189, 248, 0.45);
    box-shadow: 0 0 12px rgba(56, 189, 248, 0.55);
  }
  .empty-state {
    text-align: center;
    padding: 40px 16px;
    margin-top: 12px;
  }
  .empty-state h3 { font-size: 13px; color: var(--neon-bright); letter-spacing: 1px; margin-bottom: 8px; }
  .empty-state p { font-size: 11px; color: var(--muted); margin-bottom: 18px; line-height: 1.6; }
  .big-add { padding: 9px 18px; font-size: 12px; letter-spacing: 1px; }

  .card {
    padding: 11px 12px;
    margin-bottom: 10px;
    background: var(--panel);
  }
  .card.top-drain {
    background: var(--panel-hi);
    border-color: var(--neon);
    box-shadow: inset 0 0 22px rgba(56, 189, 248, 0.18), 0 0 14px rgba(56, 189, 248, 0.25);
  }
  .card.low {
    border-color: var(--danger);
    box-shadow: inset 0 0 20px rgba(255, 59, 107, 0.18), 0 0 14px rgba(255, 59, 107, 0.3);
  }
  .card-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }
  .card-title {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    font-weight: 700;
    font-size: 13px;
    letter-spacing: 0.6px;
  }
  .tag {
    font-size: 9px;
    padding: 1px 6px;
    border: 1px solid rgba(56, 189, 248, 0.35);
    color: var(--muted);
    letter-spacing: 0.6px;
  }
  .tag.live {
    border-color: var(--green);
    color: var(--green);
    background: rgba(0, 245, 212, 0.08);
  }
  .tag.drain {
    border-color: var(--warn);
    color: var(--warn);
    background: rgba(251, 191, 36, 0.1);
  }
  .dot-matrix-bar {
    width: 100%;
    height: 12px;
    margin-bottom: 8px;
    display: block;
  }
  .card-bottom {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 11px;
  }
  .pct-num { font-size: 13px; font-weight: 700; color: var(--neon-bright); }
  .meta { color: var(--muted); font-size: 10px; margin-left: 4px; }
  .controls { display: flex; gap: 4px; }
  .icon-btn { padding: 2px 6px; font-size: 10px; border-color: transparent; color: var(--muted); }
  .icon-btn:hover { border-color: rgba(56, 189, 248, 0.4); color: var(--neon-bright); }

  .modal-bg {
    position: fixed; inset: 0;
    background: rgba(2, 6, 15, 0.82);
    display: none; align-items: center; justify-content: center;
    padding: 14px; z-index: 50;
  }
  .modal-bg.open { display: flex; }
  .modal { padding: 14px; width: 100%; max-width: 350px; background: #061224; }
  .modal h4 { font-size: 12px; color: var(--neon-bright); letter-spacing: 1px; margin-bottom: 10px; }
  .field { margin-bottom: 9px; }
  .field label { display: block; font-size: 10px; color: var(--muted); margin-bottom: 4px; }
  .field input, .field select, .field textarea {
    width: 100%; background: #020813; border: 1px solid rgba(56, 189, 248, 0.35);
    color: var(--text); padding: 7px; font-size: 11px; outline: none;
  }
  .field input:focus, .field select:focus, .field textarea:focus { border-color: var(--neon-bright); }
  .modal-footer { display: flex; justify-content: flex-end; gap: 6px; margin-top: 10px; }
</style>
</head>
<body>
  <header class="hud-frame">
    <div class="brand-wrap">
      <div class="brand">◈ TOKENBATON // HUD</div>
      <div class="bridge-badge" title="本機橋接埠 19527 已啟動"><span class="dot"></span> LINK:19527 ONLINE</div>
    </div>
    <div class="header-actions">
      <button id="btnTop" onclick="toggleTop()">PIN</button>
      <button class="primary" onclick="openAddModal()">+ ADD</button>
    </div>
  </header>

  <div id="list"></div>

  <div id="addModal" class="modal-bg">
    <div class="modal hud-frame">
      <h4>// ADD AI NODE</h4>
      <div class="field">
        <label>PRESET</label>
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
      <div class="field"><label>LABEL</label><input id="inName" placeholder="例如：Claude Pro"></div>
      <div class="field"><label>ENDPOINT URL</label><input id="inUrl" placeholder="https://claude.ai"></div>
      <div class="modal-footer">
        <button onclick="closeModals()">CANCEL</button>
        <button class="primary" onclick="saveNewItem()">CONFIRM</button>
      </div>
    </div>
  </div>

  <div id="handoffModal" class="modal-bg">
    <div class="modal hud-frame">
      <h4>// TASK HANDOFF A → B</h4>
      <div class="field">
        <label>TARGET NODE</label>
        <select id="hoTarget"></select>
      </div>
      <div class="field">
        <label>STEP 1: 複製摘要指令貼給目前 AI</label>
        <button style="width:100%" onclick="copyExtract()">COPY EXTRACT PROMPT</button>
      </div>
      <div class="field">
        <label>STEP 2: 貼上摘要並打包交接</label>
        <textarea id="hoContext" rows="5" placeholder="貼上剛剛 AI 輸出的進度摘要..."></textarea>
      </div>
      <div class="modal-footer">
        <button onclick="closeModals()">CLOSE</button>
        <button class="primary" onclick="copyAndOpen()">DISPATCH & OPEN</button>
      </div>
    </div>
  </div>

<script>
  let items = [];
  let currentHoSource = null;

  const PRESETS = {
    claude: { name: "Claude", provider: "claude", color: "#38BDF8", url: "https://claude.ai/settings/usage" },
    chatgpt: { name: "ChatGPT", provider: "chatgpt", color: "#22D3EE", url: "https://chatgpt.com/" },
    gemini: { name: "Gemini", provider: "gemini", color: "#60A5FA", url: "https://gemini.google.com/" },
    deepseek: { name: "DeepSeek", provider: "deepseek", color: "#818CF8", url: "https://chat.deepseek.com/" },
    minimax: { name: "MiniMax", provider: "minimax", color: "#38BDF8", url: "https://platform.minimax.io/" },
    custom: { name: "My AI", provider: "custom", color: "#38BDF8", url: "" }
  };

  function renderDotBar(pct, hexColor) {
    const uid = "m_" + Math.random().toString(36).slice(2, 8);
    const fillCol = pct <= 20 ? "#FF3B6B" : (pct <= 40 ? "#FBBF24" : (hexColor || "#38BDF8"));
    return `
      <svg class="dot-matrix-bar" viewBox="0 0 300 12" preserveAspectRatio="none">
        <defs>
          <pattern id="bg_${uid}" width="6" height="4" patternUnits="userSpaceOnUse">
            <rect x="0" y="0" width="4" height="3" fill="#0A192F" />
          </pattern>
          <pattern id="fg_${uid}" width="6" height="4" patternUnits="userSpaceOnUse">
            <rect x="0" y="0" width="4" height="3" fill="${fillCol}" />
          </pattern>
        </defs>
        <rect x="0" y="0" width="300" height="12" fill="url(#bg_${uid})" />
        <rect x="0" y="0" width="${pct * 3}" height="12" fill="url(#fg_${uid})" />
      </svg>`;
  }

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
        <div class="empty-state hud-frame">
          <h3>[ NO ACTIVE AI NODES ]</h3>
          <p>點擊下方按鈕新增監控節點，或開啟瀏覽器分頁<br>透過擴充功能自動同步額度。</p>
          <button class="primary big-add" onclick="openAddModal()">+ ADD AI NODE</button>
        </div>`;
      return;
    }

    // 找出剩餘最低者（若有多個且都在消耗中，標示最高消耗）
    let lowestId = null;
    if (items.length > 1) {
      const sorted = [...items].sort((a, b) => a.remaining - b.remaining);
      if (sorted[0].remaining < 100) lowestId = sorted[0].id;
    }

    const now = Date.now() / 1000;
    el.innerHTML = items.map(it => {
      const pct = Math.round(it.remaining);
      const isLive = it.last_sync && (now - it.last_sync < 120);
      const isTopDrain = it.id === lowestId;
      return `
        <div class="card hud-frame ${pct <= 20 ? 'low' : ''} ${isTopDrain ? 'top-drain' : ''}">
          <div class="card-top">
            <div class="card-title">
              <span style="width:7px;height:7px;background:${it.color || '#38BDF8'};transform:rotate(45deg);display:inline-block;"></span>
              ${it.name}
              <span class="tag ${isLive ? 'live' : ''}">${isLive ? 'SYNC LIVE' : 'MANUAL'}</span>
              ${isTopDrain ? '<span class="tag drain">MAX DRAIN</span>' : ''}
            </div>
            <div>
              ${it.url ? `<button class="icon-btn" onclick="openUrl('${it.url}')">WEB</button>` : ''}
              <button class="icon-btn" onclick="resetItem('${it.id}')">RST</button>
              <button class="icon-btn" onclick="delItem('${it.id}')">DEL</button>
            </div>
          </div>
          ${renderDotBar(pct, it.color)}
          <div class="card-bottom">
            <div><span class="pct-num">${pct}%</span> <span class="meta">${it.reset_text || ''}</span></div>
            <div class="controls">
              <button onclick="adj('${it.id}', -5)">-5</button>
              <button onclick="adj('${it.id}', 5)">+5</button>
              <button class="primary" onclick="openHandoff('${it.id}')">HANDOFF</button>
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
      .map(t => `<option value="${t.id}">${t.name} (${Math.round(t.remaining)}%)</option>`).join("");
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

// 立即先畫一次畫面，避免等待事件卡住
render();

function bootSync() {
  if (window.pywebview && window.pywebview.api) {
    syncUI();
    setInterval(syncUI, 2000);
  } else {
    setTimeout(bootSync, 200);
  }
}
bootSync();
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
        width=410,
        height=640,
        on_top=state.data.get("topmost", True),
        background_color="#030712"
    )
    api.window = window
    webview.start()
