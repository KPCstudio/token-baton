# ⚡ TokenBaton

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/KPCstudio/token-baton)](https://github.com/KPCstudio/token-baton/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Ubuntu-lightgrey)](#download--下載)

**Desktop AI quota monitor & seamless A→B/C task handoff tool.**  
桌面版 AI 配額監控工具，當某個 AI 額度快見底時自動提醒，並一鍵把目前進度打包交棒給還有額度的其他 AI 繼續完成工作。

---

## ✨ Features / 核心特色

- **Free & Paid Tier Support**：Built-in presets for Claude, ChatGPT, Gemini, OpenCode, MiniMax, DeepSeek, and custom services.
- **Low-Quota Alert & Smart Routing**：Audio + popup warning when any service drops below your threshold (default 20%), ranking backup models by remaining quota.
- **One-Click Task Handoff (A → B / C)**：
  1. Copy a structured **Summary Extraction Prompt** for Model A before hitting the cap.
  2. Paste A's summary, pick Model B or C, and click **Copy & Open** to generate a clean handoff pack and launch the target AI.
- **Auto-Reset Countdown**：Automatically refills quotas after each rolling window (3h / 5h / 24h / custom).
- **Desktop Floating Widget**：Always-on-top pin, adjustable opacity, compact mini-mode, and local handoff history.
- **Multi-Language (i18n)**：Built-in `繁體中文`, `简体中文`, `English`, `日本語`, plus drop-in JSON locale packs.

---

## 📦 Download / 下載

Download the pre-built binary for your OS from the **[Releases Page](https://github.com/KPCstudio/token-baton/releases/latest)**:

| OS | File | Notes |
| :--- | :--- | :--- |
| **Windows** | `TokenBaton-Windows.exe` | Double-click to run directly. |
| **macOS** | `TokenBaton-macOS.zip` | Unzip and move `TokenBaton.app` to Applications. On first launch, right-click → Open (or run `xattr -cr /Applications/TokenBaton.app`). |
| **Ubuntu** | `TokenBaton-Ubuntu.tar.gz` | Extract, run `chmod +x TokenBaton && ./TokenBaton`. Install `fonts-noto-cjk` if CJK characters show as boxes. |

### Run from Source (Python 3.8+, Zero Dependencies)

```bash
git clone [https://github.com/KPCstudio/token-baton.git](https://github.com/KPCstudio/token-baton.git)
cd token-baton
python token_baton.py
