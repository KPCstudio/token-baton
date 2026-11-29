# SPDX-License-Identifier: MIT
# Copyright (c) 2026 KPCstudio

"""
TokenBaton - Cross-Platform AI Quota Monitor & Task Handoff Tool
Pass the baton seamlessly from Model A to Model B/C before hitting your limit.
Repository: https://github.com/KPCstudio/token-baton
License: MIT
Python: 3.8+ (Zero external dependencies, uses built-in tkinter)
"""

import ctypes
import datetime
import json
import os
import sys
import time
import uuid
import webbrowser
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

APP_NAME = "TokenBaton"
APP_VERSION = "1.0.0"

# Windows 高解析度防模糊
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def get_data_dir():
    """依作業系統自動選擇標準使用者資料目錄，打包執行檔後設定不遺失"""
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


def get_app_dir():
    """取得執行檔（或腳本）所在目錄，供讀取外掛語系包"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


DATA_DIR = get_data_dir()
APP_DIR = get_app_dir()
DATA_FILE = os.path.join(DATA_DIR, "token_baton_data.json")
HISTORY_FILE = os.path.join(DATA_DIR, "handoff_history.json")
USER_LOCALES_DIR = os.path.join(DATA_DIR, "locales")
APP_LOCALES_DIR = os.path.join(APP_DIR, "locales")
os.makedirs(USER_LOCALES_DIR, exist_ok=True)

# 跨平台中英日字型
if sys.platform == "win32":
    FONT_FAMILY = "Microsoft JhengHei UI"
elif sys.platform == "darwin":
    FONT_FAMILY = "PingFang TC"
else:
    FONT_FAMILY = "Noto Sans CJK TC"

# 介面配色
BG_MAIN = "#11131B"
BG_HEADER = "#0B0D13"
BG_CARD = "#1B1F2E"
BG_INPUT = "#151824"
BG_BTN = "#272D42"
BG_BTN_HOVER = "#343C57"
ACCENT = "#2563EB"
ACCENT_HOVER = "#1D4ED8"
FG_PRIMARY = "#F1F5F9"
FG_MUTED = "#94A3B8"
BAR_BG = "#0D0F17"
COLOR_WARN = "#F59E0B"
COLOR_DANGER = "#EF4444"
COLOR_FREE_BG = "#14532D"
COLOR_FREE_FG = "#86EFAC"
COLOR_PAID_BG = "#451A03"
COLOR_PAID_FG = "#FCD34D"

# ==============================================================================
# 內建多國語言包（啟動時自動掃描 locales/*.json 擴充其他語系）
# ==============================================================================
BUILTIN_LOCALES = {
    "zh-TW": {
        "_lang_name": "繁體中文",
        "app_title": "TokenBaton - AI 額度監控與接力交接",
        "header_title": "⚡ TokenBaton",
        "pin": "📌 置頂",
        "compact": "精簡",
        "expand": "展開",
        "history": "📜 紀錄",
        "opacity": "透明度",
        "tier_free": "FREE",
        "tier_paid": "PAID",
        "remaining_pct": "剩餘 {rem}%",
        "remaining_unit": "剩餘 {rem} / {total} {unit} ({pct}%)",
        "handoff_btn": "📦 交棒",
        "add_title": "新增 AI 服務",
        "edit_title": "編輯 AI 服務",
        "preset_label": "快速套用範本（免費/付費）",
        "preset_none": "-- 選擇範本快速填入 --",
        "f_name": "服務名稱",
        "f_tier": "方案類型",
        "f_tier_free": "免費版 (Free)",
        "f_tier_paid": "付費版 (Paid)",
        "f_plan": "方案標籤（如 Pro / Plus / Free / API）",
        "f_note": "備註（如帳號信箱）",
        "f_remaining": "目前剩餘量",
        "f_total": "總額度",
        "f_unit": "單位（%、次、K Token、$）",
        "f_step": "快速扣減步長",
        "f_reset_hours": "自動重置週期（小時，0=關閉）",
        "f_warn_threshold": "低額度提醒門檻（%，0=關閉）",
        "f_color": "代表色（HEX）",
        "f_url": "官方網頁／用量網址",
        "f_countdown": "手動設定倒數（分鐘，留空不變）",
        "btn_delete": "刪除項目",
        "btn_cancel": "取消",
        "btn_save": "儲存",
        "warn_title": "提醒",
        "err_title": "格式錯誤",
        "err_name_empty": "名稱不能為空！",
        "err_total_pos": "總額度必須大於 0！",
        "err_num": "額度、步長、週期與門檻請輸入數字！",
        "confirm_del_title": "確認刪除",
        "confirm_del_msg": "確定要刪除「{name}」嗎？",
        "prompt_rem_title": "更新剩餘量",
        "prompt_rem_msg": "請輸入「{name}」目前的剩餘量（總額 {total} {unit}）：",
        "alert_title": "⚠️ 額度即將見底，準備交棒！",
        "alert_body": "「{name}」[{tier}] 目前只剩 {pct}% 額度！\n是否要將目前工作打包，把接力棒交給其他還有額度的 AI？",
        "alert_best_targets": "建議接棒候選（依剩餘額度排序）：",
        "alert_no_other": "目前沒有其他可用項目。",
        "alert_btn_handoff": "📦 立即打包交棒給 {target}",
        "alert_btn_dismiss": "稍後再說",
        "ho_title": "📦 TokenBaton 任務交棒打包器 (A → B / C)",
        "ho_from": "目前執行中 (A)",
        "ho_to": "交棒給誰 (B / C)",
        "ho_step1_title": "步驟 1：在 A 額度見底前，請 A 輸出工作交接摘要",
        "ho_step1_desc": "點擊下方按鈕複製「摘要指令」貼給 A，讓它整理目前進度與未完成工作：",
        "ho_btn_copy_extract": "📋 複製給 A 的摘要指令",
        "ho_btn_open_a": "🌐 開啟 A 網頁",
        "ho_step2_title": "步驟 2：貼上 A 的摘要（或自填目前進度），封裝交給 B / C",
        "ho_task_name": "任務名稱（選填）",
        "ho_btn_paste": "📥 從剪貼簿貼上",
        "ho_btn_clear": "清空",
        "ho_extra_note": "給接手 AI 的額外要求（選填，如：先不要改動既有介面）",
        "ho_btn_copy_pkg": "📋 複製交接包",
        "ho_btn_copy_open": "🚀 複製交接包並開啟 {target}",
        "ho_copied_extract": "已複製「摘要指令」！請貼給 {source} 執行，再把它的回覆貼回步驟 2。",
        "ho_copied_pkg": "已複製交接包並寫入紀錄！直接到 {target} 貼上（Ctrl+V）即可無縫接棒。",
        "ho_empty_warn": "請先貼上 A 的摘要或輸入目前任務內容！",
        "hist_title": "📜 歷史交棒紀錄",
        "hist_empty": "目前還沒有交棒紀錄。",
        "hist_copy_again": "📋 重新複製此交接包",
        "hist_copied": "已重新複製到剪貼簿！",
        "extract_prompt": (
            "我目前的額度快用完了，準備透過 TokenBaton 將這個任務無縫轉交給另一個 AI（{target}）接手。\n"
            "請幫我用結構化 Markdown 完整打包目前的工作狀態，不要省略關鍵細節：\n"
            "1. 【最終目標】我們正在做什麼、背景與需求。\n"
            "2. 【已完成項目】已確認的結論、架構設計與完成的步驟。\n"
            "3. 【關鍵程式碼／檔案／設定】目前最新版本的關鍵片段或檔案清單。\n"
            "4. 【已排除的坑】嘗試過但失敗的方法或限制條件。\n"
            "5. 【接下來要做的事】請明確列出接手 AI 應該立刻執行的下一步。\n"
            "請直接輸出可複製的交接文件。"
        ),
        "handoff_wrapper": (
            "【TokenBaton 任務無縫交接 / Task Handoff】\n"
            "- 前一個處理模型 (From): {source} ({source_tier})\n"
            "- 接手模型 (To): {target} ({target_tier})\n"
            "- 任務主題: {task_name}\n"
            "- 交接時間: {timestamp}\n"
            "{extra_block}"
            "\n--- 以下為前一個 AI 的工作進度與上下文打包 ---\n\n"
            "{context}\n\n"
            "--- 交接文件結束 ---\n"
            "請先簡短確認你已理解上述進度與限制，接著直接從「接下來要做的事」開始繼續執行。"
        ),
    },
    "zh-CN": {
        "_lang_name": "简体中文",
        "app_title": "TokenBaton - AI 额度监控与接力交接",
        "header_title": "⚡ TokenBaton",
        "pin": "📌 置顶",
        "compact": "精简",
        "expand": "展开",
        "history": "📜 记录",
        "opacity": "透明度",
        "tier_free": "FREE",
        "tier_paid": "PAID",
        "remaining_pct": "剩余 {rem}%",
        "remaining_unit": "剩余 {rem} / {total} {unit} ({pct}%)",
        "handoff_btn": "📦 交棒",
        "add_title": "新增 AI 服务",
        "edit_title": "编辑 AI 服务",
        "preset_label": "快速套用模板（免费/付费）",
        "preset_none": "-- 选择模板快速填入 --",
        "f_name": "服务名称",
        "f_tier": "方案类型",
        "f_tier_free": "免费版 (Free)",
        "f_tier_paid": "付费版 (Paid)",
        "f_plan": "方案标签（如 Pro / Plus / Free / API）",
        "f_note": "备注（如账号邮箱）",
        "f_remaining": "当前剩余量",
        "f_total": "总额度",
        "f_unit": "单位（%、次、K Token、$）",
        "f_step": "快速扣减步长",
        "f_reset_hours": "自动重置周期（小时，0=关闭）",
        "f_warn_threshold": "低额度提醒阈值（%，0=关闭）",
        "f_color": "代表色（HEX）",
        "f_url": "官方网页/用量网址",
        "f_countdown": "手动设置倒计时（分钟，留空不变）",
        "btn_delete": "删除项目",
        "btn_cancel": "取消",
        "btn_save": "保存",
        "warn_title": "提醒",
        "err_title": "格式错误",
        "err_name_empty": "名称不能为空！",
        "err_total_pos": "总额度必须大于 0！",
        "err_num": "额度、步长、周期与阈值请输入数字！",
        "confirm_del_title": "确认删除",
        "confirm_del_msg": "确定要删除「{name}」吗？",
        "prompt_rem_title": "更新剩余量",
        "prompt_rem_msg": "请输入「{name}」当前的剩余量（总额 {total} {unit}）：",
        "alert_title": "⚠️ 额度即将见底，准备交棒！",
        "alert_body": "「{name}」[{tier}] 当前仅剩 {pct}% 额度！\n是否要将当前工作打包，把接力棒交给其他还有额度的 AI？",
        "alert_best_targets": "建议接棒候选（按剩余额度排序）：",
        "alert_no_other": "目前没有其他可用项目。",
        "alert_btn_handoff": "📦 立即打包交棒给 {target}",
        "alert_btn_dismiss": "稍后再说",
        "ho_title": "📦 TokenBaton 任务交棒打包器 (A → B / C)",
        "ho_from": "当前执行中 (A)",
        "ho_to": "交棒给谁 (B / C)",
        "ho_step1_title": "步骤 1：在 A 额度见底前，让 A 输出工作交接摘要",
        "ho_step1_desc": "点击下方按钮复制「摘要指令」贴给 A，让它整理当前进度与未完成工作：",
        "ho_btn_copy_extract": "📋 复制给 A 的摘要指令",
        "ho_btn_open_a": "🌐 打开 A 网页",
        "ho_step2_title": "步骤 2：粘贴 A 的摘要（或手填进度），封装交给 B / C",
        "ho_task_name": "任务名称（选填）",
        "ho_btn_paste": "📥 从剪贴板粘贴",
        "ho_btn_clear": "清空",
        "ho_extra_note": "给接手 AI 的额外要求（选填）",
        "ho_btn_copy_pkg": "📋 复制交接包",
        "ho_btn_copy_open": "🚀 复制交接包并打开 {target}",
        "ho_copied_extract": "已复制「摘要指令」！请贴给 {source} 执行，再把回复贴回步骤 2。",
        "ho_copied_pkg": "已复制交接包并写入记录！直接到 {target} 粘贴（Ctrl+V）即可无缝接棒。",
        "ho_empty_warn": "请先粘贴 A 的摘要或输入当前任务内容！",
        "hist_title": "📜 历史交棒记录",
        "hist_empty": "目前还没有交棒记录。",
        "hist_copy_again": "📋 重新复制此交接包",
        "hist_copied": "已重新复制到剪贴板！",
        "extract_prompt": (
            "我目前的额度快用完了，准备通过 TokenBaton 将这个任务无缝转交给另一个 AI（{target}）接手。\n"
            "请帮我用结构化 Markdown 完整打包当前的工作状态，不要省略关键细节：\n"
            "1. 【最终目标】我们正在做什么、背景与需求。\n"
            "2. 【已完成项目】已确认的结论、架构设计与完成的步骤。\n"
            "3. 【关键代码/文件/配置】当前最新版本的重点片段或文件清单。\n"
            "4. 【已排除的坑】尝试过但失败的方法或限制条件。\n"
            "5. 【接下来要做的事】请明确列出接手 AI 应该立刻执行的下一步。\n"
            "请直接输出可复制的交接文档。"
        ),
        "handoff_wrapper": (
            "【TokenBaton 任务无缝交接 / Task Handoff】\n"
            "- 前一个处理模型 (From): {source} ({source_tier})\n"
            "- 接手模型 (To): {target} ({target_tier})\n"
            "- 任务主题: {task_name}\n"
            "- 交接时间: {timestamp}\n"
            "{extra_block}"
            "\n--- 以下为前一个 AI 的工作进度与上下文打包 ---\n\n"
            "{context}\n\n"
            "--- 交接文档结束 ---\n"
            "请先简短确认你已理解上述进度与限制，接着直接从「接下来要做的事」开始继续执行。"
        ),
    },
    "en": {
        "_lang_name": "English",
        "app_title": "TokenBaton - AI Quota Monitor & Handoff",
        "header_title": "⚡ TokenBaton",
        "pin": "📌 Pin",
        "compact": "Mini",
        "expand": "Full",
        "history": "📜 Log",
        "opacity": "Opacity",
        "tier_free": "FREE",
        "tier_paid": "PAID",
        "remaining_pct": "{rem}% left",
        "remaining_unit": "{rem} / {total} {unit} left ({pct}%)",
        "handoff_btn": "📦 Pass",
        "add_title": "Add AI Service",
        "edit_title": "Edit AI Service",
        "preset_label": "Quick Preset (Free / Paid)",
        "preset_none": "-- Choose a preset to autofill --",
        "f_name": "Service Name",
        "f_tier": "Plan Tier",
        "f_tier_free": "Free Plan",
        "f_tier_paid": "Paid Plan",
        "f_plan": "Plan Badge (e.g., Pro / Plus / Free / API)",
        "f_note": "Note (e.g., Account Email)",
        "f_remaining": "Current Remaining",
        "f_total": "Total Quota",
        "f_unit": "Unit (%, msgs, K Tokens, $)",
        "f_step": "Quick Decrement Step",
        "f_reset_hours": "Auto-Reset Cycle (hours, 0=off)",
        "f_warn_threshold": "Low-Quota Alert Threshold (%, 0=off)",
        "f_color": "Accent Color (HEX)",
        "f_url": "Usage / Chat URL",
        "f_countdown": "Manual Reset Timer (mins, blank=keep)",
        "btn_delete": "Delete",
        "btn_cancel": "Cancel",
        "btn_save": "Save",
        "warn_title": "Warning",
        "err_title": "Invalid Input",
        "err_name_empty": "Service name cannot be empty.",
        "err_total_pos": "Total quota must be greater than 0.",
        "err_num": "Please enter valid numbers for quota, step, cycle, and threshold.",
        "confirm_del_title": "Confirm Delete",
        "confirm_del_msg": "Delete \"{name}\"?",
        "prompt_rem_title": "Update Remaining Quota",
        "prompt_rem_msg": "Enter remaining quota for \"{name}\" (Total: {total} {unit}):",
        "alert_title": "⚠️ Low Quota — Time to Pass the Baton!",
        "alert_body": "\"{name}\" [{tier}] is down to {pct}% remaining!\nPackage the current task and pass the baton to another AI?",
        "alert_best_targets": "Recommended backup AIs (sorted by remaining quota):",
        "alert_no_other": "No other services configured.",
        "alert_btn_handoff": "📦 Pass Baton to {target}",
        "alert_btn_dismiss": "Dismiss",
        "ho_title": "📦 TokenBaton Handoff Packager (A → B / C)",
        "ho_from": "Current AI (A)",
        "ho_to": "Pass Baton to (B / C)",
        "ho_step1_title": "Step 1: Ask A for a structured summary before hitting the cap",
        "ho_step1_desc": "Copy the extraction prompt below and paste it into A to dump current progress:",
        "ho_btn_copy_extract": "📋 Copy Summary Prompt for A",
        "ho_btn_open_a": "🌐 Open A",
        "ho_step2_title": "Step 2: Paste A's summary (or notes) and pass to B / C",
        "ho_task_name": "Task Title (optional)",
        "ho_btn_paste": "📥 Paste Clipboard",
        "ho_btn_clear": "Clear",
        "ho_extra_note": "Extra instructions for receiving AI (optional)",
        "ho_btn_copy_pkg": "📋 Copy Handoff Pack",
        "ho_btn_copy_open": "🚀 Copy & Open {target}",
        "ho_copied_extract": "Summary prompt copied! Paste it into {source}, then paste its reply into Step 2.",
        "ho_copied_pkg": "Handoff pack copied & saved! Paste (Ctrl+V) directly into {target} to continue.",
        "ho_empty_warn": "Please paste A's summary or describe the task first.",
        "hist_title": "📜 Handoff History",
        "hist_empty": "No handoff records yet.",
        "hist_copy_again": "📋 Copy Again",
        "hist_copied": "Copied to clipboard!",
        "extract_prompt": (
            "I am about to hit my usage limit and need to pass this task seamlessly to another AI ({target}) via TokenBaton.\n"
            "Please package our entire current state in structured Markdown without omitting key details:\n"
            "1. [Goal] What we are building/solving, background, and requirements.\n"
            "2. [Completed] Confirmed decisions, architecture, and finished steps.\n"
            "3. [Key Code / Files / Config] Latest critical snippets or file paths.\n"
            "4. [Constraints & Dead Ends] Things we tried that failed or must be avoided.\n"
            "5. [Immediate Next Steps] Exact next actions the receiving AI should execute immediately.\n"
            "Output a clean, copy-ready handoff brief."
        ),
        "handoff_wrapper": (
            "[TokenBaton TASK HANDOFF PACKAGE]\n"
            "- From Model: {source} ({source_tier})\n"
            "- To Model: {target} ({target_tier})\n"
            "- Task: {task_name}\n"
            "- Timestamp: {timestamp}\n"
            "{extra_block}"
            "\n--- CONTEXT FROM PREVIOUS AI ---\n\n"
            "{context}\n\n"
            "--- END OF HANDOFF ---\n"
            "Briefly confirm you understand the current state and constraints, then continue directly from the Immediate Next Steps."
        ),
    },
    "ja": {
        "_lang_name": "日本語",
        "app_title": "TokenBaton - AI 枠監視＆バトンタッチ引き継ぎ",
        "header_title": "⚡ TokenBaton",
        "pin": "📌 最前面",
        "compact": "縮小",
        "expand": "展開",
        "history": "📜 履歴",
        "opacity": "透明度",
        "tier_free": "FREE",
        "tier_paid": "PAID",
        "remaining_pct": "残り {rem}%",
        "remaining_unit": "残り {rem} / {total} {unit} ({pct}%)",
        "handoff_btn": "📦 引継",
        "add_title": "AI サービスを追加",
        "edit_title": "AI サービスを編集",
        "preset_label": "プリセット（無料 / 有料）",
        "preset_none": "-- テンプレートから選択 --",
        "f_name": "サービス名",
        "f_tier": "プラン区分",
        "f_tier_free": "無料プラン (Free)",
        "f_tier_paid": "有料プラン (Paid)",
        "f_plan": "プランラベル (Pro / Plus / Free / API)",
        "f_note": "メモ（アカウント名など）",
        "f_remaining": "現在の残量",
        "f_total": "合計枠",
        "f_unit": "単位 (% / 回 / K Token / $)",
        "f_step": "クイック減算幅",
        "f_reset_hours": "自動リセット周期（時間、0=無効）",
        "f_warn_threshold": "残量アラート閾値（%、0=無効）",
        "f_color": "テーマカラー (HEX)",
        "f_url": "公式・使用量ページ URL",
        "f_countdown": "手動リセット設定（分、空欄で維持）",
        "btn_delete": "削除",
        "btn_cancel": "キャンセル",
        "btn_save": "保存",
        "warn_title": "注意",
        "err_title": "入力エラー",
        "err_name_empty": "サービス名を入力してください。",
        "err_total_pos": "合計枠は 0 より大きい値を指定してください。",
        "err_num": "数値項目には正しい数字を入力してください。",
        "confirm_del_title": "削除の確認",
        "confirm_del_msg": "「{name}」を削除しますか？",
        "prompt_rem_title": "残量を更新",
        "prompt_rem_msg": "「{name}」の現在の残量を入力（合計 {total} {unit}）：",
        "alert_title": "⚠️ 残量低下 — バトンタッチの準備！",
        "alert_body": "「{name}」[{tier}] の残量が {pct}% です。\n現在の作業をまとめて、他の AI にバトンを渡しますか？",
        "alert_best_targets": "引き継ぎ候補（残量が多い順）：",
        "alert_no_other": "他の登録サービスがありません。",
        "alert_btn_handoff": "📦 {target} へバトンを渡す",
        "alert_btn_dismiss": "あとで",
        "ho_title": "📦 TokenBaton タスク引き継ぎパッカー (A → B / C)",
        "ho_from": "現在の AI (A)",
        "ho_to": "引き継ぎ先 (B / C)",
        "ho_step1_title": "Step 1：制限前に A から作業サマリーを出力させる",
        "ho_step1_desc": "下のボタンで「要約プロンプト」をコピーして A に貼り付けてください：",
        "ho_btn_copy_extract": "📋 A 用の要約プロンプトをコピー",
        "ho_btn_open_a": "🌐 A を開く",
        "ho_step2_title": "Step 2：A の要約を貼り付けて B / C 用にパッケージ化",
        "ho_task_name": "タスク名（任意）",
        "ho_btn_paste": "📥 クリップボードから貼付",
        "ho_btn_clear": "クリア",
        "ho_extra_note": "引き継ぎ先 AI への追加指示（任意）",
        "ho_btn_copy_pkg": "📋 引き継ぎパックをコピー",
        "ho_btn_copy_open": "🚀 コピーして {target} を開く",
        "ho_copied_extract": "要約プロンプトをコピーしました！{source} に実行させ、結果を Step 2 に貼り付けてください。",
        "ho_copied_pkg": "引き継ぎパックをコピー＆保存しました！{target} に貼り付けて続行できます。",
        "ho_empty_warn": "A の要約または作業内容を入力してください。",
        "hist_title": "📜 引き継ぎ履歴",
        "hist_empty": "履歴はまだありません。",
        "hist_copy_again": "📋 もう一度コピー",
        "hist_copied": "クリップボードにコピーしました！",
        "extract_prompt": (
            "まもなく利用上限に達するため、TokenBaton を使ってこの作業を別の AI（{target}）へシームレスに引き継ぎます。\n"
            "重要な詳細を省略せず、現在の作業状態を構造化 Markdown でまとめてください：\n"
            "1. 【最終目標】目的・背景・要件。\n"
            "2. 【完了済み】合意した設計・決定事項・完了した手順。\n"
            "3. 【重要コード／ファイル／設定】最新の重要箇所やファイル一覧。\n"
            "4. 【制約・失敗した試み】避けるべきアプローチや前提条件。\n"
            "5. 【次のアクション】引き継ぎ先 AI が直ちに実行すべき手順。\n"
            "そのままコピーして使える引き継ぎドキュメントとして出力してください。"
        ),
        "handoff_wrapper": (
            "【TokenBaton タスク引き継ぎ / Task Handoff】\n"
            "- 引き継ぎ元 (From): {source} ({source_tier})\n"
            "- 引き継ぎ先 (To): {target} ({target_tier})\n"
            "- タスク名: {task_name}\n"
            "- 日時: {timestamp}\n"
            "{extra_block}"
            "\n--- 前の AI からの進捗・コンテキスト ---\n\n"
            "{context}\n\n"
            "--- 引き継ぎ終了 ---\n"
            "まず上記の進捗と制約を理解したことを簡潔に確認し、そのまま「次のアクション」から作業を続行してください。"
        ),
    },
}

# 免費版 & 付費版快速範本
PLAN_PRESETS = [
    {"label": "Claude - Free (5h)", "name": "Claude", "tier": "free", "plan": "Free", "total": 100.0, "unit": "%", "step": 10.0, "reset_hours": 5.0, "color": "#D97757", "url": "https://claude.ai/settings/usage"},
    {"label": "Claude - Pro / Max (Paid, 5h)", "name": "Claude", "tier": "paid", "plan": "Pro", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 5.0, "color": "#D97757", "url": "https://claude.ai/settings/usage"},
    {"label": "ChatGPT - Free (5h)", "name": "GPT", "tier": "free", "plan": "Free", "total": 100.0, "unit": "%", "step": 10.0, "reset_hours": 5.0, "color": "#10A37F", "url": "https://chatgpt.com/"},
    {"label": "ChatGPT - Plus / Pro (Paid, 3h)", "name": "GPT", "tier": "paid", "plan": "Plus", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 3.0, "color": "#10A37F", "url": "https://chatgpt.com/"},
    {"label": "Gemini - Free (24h)", "name": "Gemini", "tier": "free", "plan": "Free", "total": 100.0, "unit": "%", "step": 10.0, "reset_hours": 24.0, "color": "#3B82F6", "url": "https://gemini.google.com/"},
    {"label": "Gemini - AI Plus (Paid, 24h)", "name": "Gemini Plus", "tier": "paid", "plan": "Plus", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "color": "#A855F7", "url": "https://gemini.google.com/"},
    {"label": "Gemini - AI Pro (Paid, 24h)", "name": "Gemini Pro", "tier": "paid", "plan": "Pro", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "color": "#6366F1", "url": "https://gemini.google.com/"},
    {"label": "OpenCode - Free / Zen", "name": "OpenCode", "tier": "free", "plan": "Free", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "color": "#38BDF8", "url": "https://opencode.ai/"},
    {"label": "OpenCode - Paid / API", "name": "OpenCode", "tier": "paid", "plan": "Paid", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "color": "#0EA5E9", "url": "https://opencode.ai/"},
    {"label": "MiniMax - Free", "name": "MiniMax", "tier": "free", "plan": "Free", "total": 100.0, "unit": "%", "step": 10.0, "reset_hours": 24.0, "color": "#EC4899", "url": "https://platform.minimax.io/"},
    {"label": "MiniMax - Coding Plan (Paid, 5h)", "name": "MiniMax", "tier": "paid", "plan": "Paid", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 5.0, "color": "#EC4899", "url": "https://platform.minimax.io/"},
    {"label": "DeepSeek - Free / API", "name": "DeepSeek", "tier": "free", "plan": "Free", "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "color": "#4F46E5", "url": "https://chat.deepseek.com/"},
]

# 預設預載清單（Claude, OpenCode, MiniMax, GPT, Gemini Pro*2, Gemini Plus*1）
DEFAULT_ITEMS = [
    {"id": "claude-1", "name": "Claude", "tier": "paid", "plan": "Pro", "note": "5h", "remaining": 100.0, "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 5.0, "warn_threshold": 20.0, "alerted": False, "reset_at": None, "color": "#D97757", "url": "https://claude.ai/settings/usage"},
    {"id": "opencode-1", "name": "OpenCode", "tier": "free", "plan": "Free", "note": "Coding", "remaining": 100.0, "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "warn_threshold": 20.0, "alerted": False, "reset_at": None, "color": "#38BDF8", "url": "https://opencode.ai/"},
    {"id": "minimax-1", "name": "MiniMax", "tier": "paid", "plan": "Paid", "note": "5h", "remaining": 100.0, "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 5.0, "warn_threshold": 20.0, "alerted": False, "reset_at": None, "color": "#EC4899", "url": "https://platform.minimax.io/"},
    {"id": "gpt-1", "name": "GPT", "tier": "paid", "plan": "Plus", "note": "3h", "remaining": 100.0, "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 3.0, "warn_threshold": 20.0, "alerted": False, "reset_at": None, "color": "#10A37F", "url": "https://chatgpt.com/"},
    {"id": "gemini-pro-1", "name": "Gemini Pro #1", "tier": "paid", "plan": "Pro", "note": "Acc A", "remaining": 100.0, "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "warn_threshold": 20.0, "alerted": False, "reset_at": None, "color": "#6366F1", "url": "https://gemini.google.com/"},
    {"id": "gemini-pro-2", "name": "Gemini Pro #2", "tier": "paid", "plan": "Pro", "note": "Acc B", "remaining": 100.0, "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "warn_threshold": 20.0, "alerted": False, "reset_at": None, "color": "#818CF8", "url": "https://gemini.google.com/"},
    {"id": "gemini-plus-1", "name": "Gemini Plus #1", "tier": "paid", "plan": "Plus", "note": "Plus", "remaining": 100.0, "total": 100.0, "unit": "%", "step": 5.0, "reset_hours": 24.0, "warn_threshold": 20.0, "alerted": False, "reset_at": None, "color": "#A855F7", "url": "https://gemini.google.com/"},
]


def load_all_locales():
    locales = {k: dict(v) for k, v in BUILTIN_LOCALES.items()}
    for folder in (APP_LOCALES_DIR, USER_LOCALES_DIR):
        if os.path.isdir(folder):
            for fname in os.listdir(folder):
                if fname.endswith(".json"):
                    code = os.path.splitext(fname)[0]
                    try:
                        with open(os.path.join(folder, fname), "r", encoding="utf-8") as f:
                            custom = json.load(f)
                        if isinstance(custom, dict):
                            base = dict(locales.get(code, locales["en"]))
                            base.update(custom)
                            locales[code] = base
                    except Exception:
                        pass
    return locales


def fmt_num(val):
    try:
        v = float(val)
        return str(int(v)) if v.is_integer() else f"{v:.1f}"
    except Exception:
        return str(val)


def fmt_countdown(seconds):
    s = max(0, int(seconds))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{sec:02d}"


def item_pct(item):
    total = max(0.0001, float(item.get("total", 100.0)))
    return max(0.0, min(100.0, float(item.get("remaining", 0.0)) / total * 100.0))


class LowQuotaAlertDialog(tk.Toplevel):
    def __init__(self, app, source_item, candidates):
        super().__init__(app.root)
        self.app = app
        self.source_item = source_item
        self.candidates = candidates
        t = app.t

        self.title(t("alert_title"))
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(app.root)
        self.attributes("-topmost", True)

        wrap = tk.Frame(self, bg=BG_MAIN, padx=18, pady=16)
        wrap.pack(fill="both", expand=True)

        tier_label = source_item.get("plan") or t(f"tier_{source_item.get('tier', 'paid')}")
        pct = int(round(item_pct(source_item)))

        tk.Label(
            wrap, text=t("alert_title"), bg=BG_MAIN, fg=COLOR_DANGER,
            font=(FONT_FAMILY, 12, "bold"), anchor="w"
        ).pack(fill="x")

        tk.Label(
            wrap,
            text=t("alert_body", name=source_item["name"], tier=tier_label, pct=pct),
            bg=BG_MAIN, fg=FG_PRIMARY, font=(FONT_FAMILY, 9),
            justify="left", wraplength=340, anchor="w"
        ).pack(fill="x", pady=(8, 12))

        tk.Label(
            wrap, text=t("alert_best_targets"), bg=BG_MAIN, fg=FG_MUTED,
            font=(FONT_FAMILY, 8, "bold"), anchor="w"
        ).pack(fill="x", pady=(0, 6))

        if candidates:
            for cand in candidates[:3]:
                cpct = int(round(item_pct(cand)))
                ctier = t(f"tier_{cand.get('tier', 'paid')}")
                row = tk.Frame(wrap, bg=BG_CARD, padx=10, pady=6)
                row.pack(fill="x", pady=3)

                tk.Label(
                    row, text=f"{cand['name']} [{ctier}] — {cpct}%",
                    bg=BG_CARD, fg=FG_PRIMARY, font=(FONT_FAMILY, 9, "bold")
                ).pack(side="left")

                tk.Button(
                    row, text=t("handoff_btn"), bg=ACCENT, fg=FG_PRIMARY,
                    activebackground=ACCENT_HOVER, activeforeground=FG_PRIMARY,
                    relief="flat", font=(FONT_FAMILY, 8, "bold"), padx=8, pady=2,
                    command=lambda c=cand: self._handoff(c)
                ).pack(side="right")
        else:
            tk.Label(
                wrap, text=t("alert_no_other"), bg=BG_MAIN, fg=FG_MUTED,
                font=(FONT_FAMILY, 9)
            ).pack(anchor="w", pady=4)

        btn_bar = tk.Frame(wrap, bg=BG_MAIN, pady=10)
        btn_bar.pack(fill="x")

        if candidates:
            best = candidates[0]
            tk.Button(
                btn_bar, text=t("alert_btn_handoff", target=best["name"]),
                bg=ACCENT, fg=FG_PRIMARY, activebackground=ACCENT_HOVER,
                activeforeground=FG_PRIMARY, relief="flat",
                font=(FONT_FAMILY, 9, "bold"), padx=12, pady=5,
                command=lambda: self._handoff(best)
            ).pack(side="left")

        tk.Button(
            btn_bar, text=t("alert_btn_dismiss"), bg=BG_BTN, fg=FG_PRIMARY,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9), padx=12, pady=5,
            command=self.destroy
        ).pack(side="right")

    def _handoff(self, target_item):
        self.destroy()
        self.app.open_handoff(self.source_item["id"], target_item["id"])


class HandoffDialog(tk.Toplevel):
    def __init__(self, app, source_id, target_id=None):
        super().__init__(app.root)
        self.app = app
        self.t = app.t

        self.title(self.t("ho_title"))
        self.configure(bg=BG_MAIN)
        self.geometry("580x610")
        self.minsize(480, 520)
        self.transient(app.root)
        self.attributes("-topmost", app.topmost)

        self.source_item = app.get_item(source_id) or app.items[0]
        others = [it for it in app.items if it["id"] != self.source_item["id"]]
        others.sort(key=item_pct, reverse=True)
        self.candidates = others if others else [self.source_item]

        self.target_map = {}
        target_labels = []
        default_idx = 0
        for idx, cand in enumerate(self.candidates):
            tier_txt = self.t(f"tier_{cand.get('tier', 'paid')}")
            plan_txt = cand.get("plan", "")
            badge = f"{tier_txt}/{plan_txt}" if plan_txt else tier_txt
            lbl = f"{cand['name']} [{badge}] — {int(round(item_pct(cand)))}%"
            target_labels.append(lbl)
            self.target_map[lbl] = cand
            if target_id and cand["id"] == target_id:
                default_idx = idx

        wrap = tk.Frame(self, bg=BG_MAIN, padx=16, pady=12)
        wrap.pack(fill="both", expand=True)

        route_card = tk.Frame(wrap, bg=BG_CARD, padx=12, pady=10)
        route_card.pack(fill="x", pady=(0, 10))

        src_tier = self.t(f"tier_{self.source_item.get('tier', 'paid')}")
        tk.Label(
            route_card, text=self.t("ho_from"), bg=BG_CARD, fg=FG_MUTED,
            font=(FONT_FAMILY, 8)
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            route_card,
            text=f"{self.source_item['name']} [{src_tier}] ({int(round(item_pct(self.source_item)))}%)",
            bg=BG_CARD, fg=COLOR_WARN, font=(FONT_FAMILY, 10, "bold")
        ).grid(row=1, column=0, sticky="w", padx=(0, 12))

        tk.Label(
            route_card, text="➔", bg=BG_CARD, fg=FG_MUTED,
            font=(FONT_FAMILY, 14, "bold")
        ).grid(row=0, column=1, rowspan=2, padx=10)

        tk.Label(
            route_card, text=self.t("ho_to"), bg=BG_CARD, fg=FG_MUTED,
            font=(FONT_FAMILY, 8)
        ).grid(row=0, column=2, sticky="w")
        self.target_var = tk.StringVar(value=target_labels[default_idx])
        self.target_combo = ttk.Combobox(
            route_card, textvariable=self.target_var, values=target_labels,
            state="readonly", width=34, font=(FONT_FAMILY, 9)
        )
        self.target_combo.grid(row=1, column=2, sticky="ew")
        self.target_combo.bind("<<ComboboxSelected>>", self._on_target_change)
        route_card.columnconfigure(2, weight=1)

        s1 = tk.Frame(wrap, bg=BG_CARD, padx=12, pady=10)
        s1.pack(fill="x", pady=(0, 10))

        tk.Label(
            s1, text=self.t("ho_step1_title"), bg=BG_CARD, fg=FG_PRIMARY,
            font=(FONT_FAMILY, 9, "bold"), anchor="w"
        ).pack(fill="x")
        tk.Label(
            s1, text=self.t("ho_step1_desc"), bg=BG_CARD, fg=FG_MUTED,
            font=(FONT_FAMILY, 8), anchor="w", wraplength=520, justify="left"
        ).pack(fill="x", pady=(2, 8))

        s1_btns = tk.Frame(s1, bg=BG_CARD)
        s1_btns.pack(fill="x")
        tk.Button(
            s1_btns, text=self.t("ho_btn_copy_extract"), bg=ACCENT, fg=FG_PRIMARY,
            activebackground=ACCENT_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9, "bold"), padx=10, pady=4,
            command=self._copy_extract_prompt
        ).pack(side="left")

        if self.source_item.get("url"):
            tk.Button(
                s1_btns, text=self.t("ho_btn_open_a"), bg=BG_BTN, fg=FG_PRIMARY,
                activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
                relief="flat", font=(FONT_FAMILY, 9), padx=10, pady=4,
                command=lambda: webbrowser.open(self.source_item["url"])
            ).pack(side="left", padx=(8, 0))

        s2 = tk.Frame(wrap, bg=BG_CARD, padx=12, pady=10)
        s2.pack(fill="both", expand=True)

        tk.Label(
            s2, text=self.t("ho_step2_title"), bg=BG_CARD, fg=FG_PRIMARY,
            font=(FONT_FAMILY, 9, "bold"), anchor="w"
        ).pack(fill="x", pady=(0, 6))

        top_inputs = tk.Frame(s2, bg=BG_CARD)
        top_inputs.pack(fill="x", pady=(0, 6))
        tk.Label(
            top_inputs, text=self.t("ho_task_name"), bg=BG_CARD, fg=FG_MUTED,
            font=(FONT_FAMILY, 8)
        ).pack(side="left", padx=(0, 6))
        self.task_entry = tk.Entry(
            top_inputs, bg=BG_INPUT, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9)
        )
        self.task_entry.pack(side="left", fill="x", expand=True, ipady=3)

        tk.Button(
            top_inputs, text=self.t("ho_btn_paste"), bg=BG_BTN, fg=FG_PRIMARY,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 8), padx=8, pady=2,
            command=self._paste_clipboard
        ).pack(side="left", padx=(6, 0))

        tk.Button(
            top_inputs, text=self.t("ho_btn_clear"), bg=BG_BTN, fg=FG_MUTED,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 8), padx=6, pady=2,
            command=lambda: self.context_text.delete("1.0", "end")
        ).pack(side="left", padx=(4, 0))

        self.context_text = tk.Text(
            s2, bg=BG_INPUT, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9), wrap="word", height=10
        )
        self.context_text.pack(fill="both", expand=True, pady=(0, 8))

        tk.Label(
            s2, text=self.t("ho_extra_note"), bg=BG_CARD, fg=FG_MUTED,
            font=(FONT_FAMILY, 8), anchor="w"
        ).pack(fill="x")
        self.extra_entry = tk.Entry(
            s2, bg=BG_INPUT, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9)
        )
        self.extra_entry.pack(fill="x", pady=(2, 8), ipady=3)

        self.status_lbl = tk.Label(
            wrap, text="", bg=BG_MAIN, fg="#34D399", font=(FONT_FAMILY, 8), anchor="w"
        )
        self.status_lbl.pack(fill="x", pady=(6, 4))

        bottom_btns = tk.Frame(wrap, bg=BG_MAIN)
        bottom_btns.pack(fill="x")

        tk.Button(
            bottom_btns, text=self.t("ho_btn_copy_pkg"), bg=BG_BTN, fg=FG_PRIMARY,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9, "bold"), padx=12, pady=6,
            command=lambda: self._package_and_copy(open_browser=False)
        ).pack(side="left")

        self.btn_copy_open = tk.Button(
            bottom_btns,
            text=self.t("ho_btn_copy_open", target=self._get_target()["name"]),
            bg="#059669", fg=FG_PRIMARY, activebackground="#047857",
            activeforeground=FG_PRIMARY, relief="flat",
            font=(FONT_FAMILY, 9, "bold"), padx=14, pady=6,
            command=lambda: self._package_and_copy(open_browser=True)
        )
        self.btn_copy_open.pack(side="right")

    def _get_target(self):
        return self.target_map.get(self.target_var.get(), self.candidates[0])

    def _on_target_change(self, _event=None):
        target = self._get_target()
        self.btn_copy_open.config(text=self.t("ho_btn_copy_open", target=target["name"]))

    def _copy_to_clipboard(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()

    def _copy_extract_prompt(self):
        target = self._get_target()
        prompt = self.t("extract_prompt", target=target["name"])
        self._copy_to_clipboard(prompt)
        self.status_lbl.config(
            text=self.t("ho_copied_extract", source=self.source_item["name"]),
            fg="#38BDF8"
        )

    def _paste_clipboard(self):
        try:
            clip = self.clipboard_get()
            if clip:
                self.context_text.delete("1.0", "end")
                self.context_text.insert("1.0", clip)
        except Exception:
            pass

    def _package_and_copy(self, open_browser=False):
        raw_context = self.context_text.get("1.0", "end").strip()
        if not raw_context:
            messagebox.showwarning(self.t("warn_title"), self.t("ho_empty_warn"), parent=self)
            return

        target = self._get_target()
        task_name = self.task_entry.get().strip() or "Untitled Task"
        extra = self.extra_entry.get().strip()
        extra_block = f"- Extra Instructions: {extra}\n" if extra else ""
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

        src_tier = f"{self.t('tier_' + self.source_item.get('tier', 'paid'))} / {self.source_item.get('plan', '')}".strip(" /")
        tgt_tier = f"{self.t('tier_' + target.get('tier', 'paid'))} / {target.get('plan', '')}".strip(" /")

        package = self.t(
            "handoff_wrapper",
            source=self.source_item["name"],
            source_tier=src_tier,
            target=target["name"],
            target_tier=tgt_tier,
            task_name=task_name,
            timestamp=ts,
            extra_block=extra_block,
            context=raw_context,
        )

        self._copy_to_clipboard(package)
        self.app.append_history({
            "timestamp": ts,
            "source": self.source_item["name"],
            "target": target["name"],
            "task": task_name,
            "package": package,
        })
        self.status_lbl.config(text=self.t("ho_copied_pkg", target=target["name"]), fg="#34D399")

        if open_browser and target.get("url"):
            webbrowser.open(target["url"])


class HistoryDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        t = app.t
        self.title(t("hist_title"))
        self.configure(bg=BG_MAIN)
        self.geometry("520x460")
        self.transient(app.root)
        self.attributes("-topmost", app.topmost)

        records = app.load_history()
        wrap = tk.Frame(self, bg=BG_MAIN, padx=14, pady=12)
        wrap.pack(fill="both", expand=True)

        if not records:
            tk.Label(
                wrap, text=t("hist_empty"), bg=BG_MAIN, fg=FG_MUTED,
                font=(FONT_FAMILY, 10)
            ).pack(pady=40)
            return

        self.records = list(reversed(records))
        top_list = tk.Listbox(
            wrap, bg=BG_CARD, fg=FG_PRIMARY, selectbackground=ACCENT,
            relief="flat", font=(FONT_FAMILY, 9), height=7
        )
        top_list.pack(fill="x", pady=(0, 8))

        for rec in self.records:
            top_list.insert("end", f"[{rec['timestamp']}] {rec['source']} ➔ {rec['target']}  |  {rec['task']}")

        self.preview = tk.Text(
            wrap, bg=BG_INPUT, fg=FG_PRIMARY, relief="flat",
            font=(FONT_FAMILY, 9), wrap="word"
        )
        self.preview.pack(fill="both", expand=True, pady=(0, 8))

        def on_select(_e=None):
            sel = top_list.curselection()
            if not sel:
                return
            self.preview.delete("1.0", "end")
            self.preview.insert("1.0", self.records[sel[0]]["package"])

        top_list.bind("<<ListboxSelect>>", on_select)
        top_list.selection_set(0)
        on_select()

        btn_row = tk.Frame(wrap, bg=BG_MAIN)
        btn_row.pack(fill="x")
        self.msg_lbl = tk.Label(btn_row, text="", bg=BG_MAIN, fg="#34D399", font=(FONT_FAMILY, 8))
        self.msg_lbl.pack(side="left")

        def copy_selected():
            txt = self.preview.get("1.0", "end").strip()
            if txt:
                self.clipboard_clear()
                self.clipboard_append(txt)
                self.update()
                self.msg_lbl.config(text=t("hist_copied"))

        tk.Button(
            btn_row, text=t("hist_copy_again"), bg=ACCENT, fg=FG_PRIMARY,
            activebackground=ACCENT_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9, "bold"), padx=12, pady=5,
            command=copy_selected
        ).pack(side="right")


class EditDialog(tk.Toplevel):
    def __init__(self, app, item, on_save, on_delete=None):
        super().__init__(app.root)
        self.app = app
        self.t = app.t
        self.item = dict(item)
        self.on_save = on_save
        self.on_delete = on_delete

        self.title(self.t("edit_title") if on_delete else self.t("add_title"))
        self.configure(bg=BG_MAIN)
        self.resizable(False, False)
        self.transient(app.root)
        self.grab_set()
        self.attributes("-topmost", app.topmost)

        container = tk.Frame(self, bg=BG_MAIN, padx=16, pady=12)
        container.pack(fill="both", expand=True)
        row_idx = 0

        if not on_delete:
            tk.Label(
                container, text=self.t("preset_label"), bg=BG_MAIN, fg="#38BDF8",
                font=(FONT_FAMILY, 9, "bold"), anchor="w"
            ).grid(row=row_idx, column=0, sticky="w", pady=(0, 8), padx=(0, 10))
            preset_names = [self.t("preset_none")] + [p["label"] for p in PLAN_PRESETS]
            self.preset_var = tk.StringVar(value=preset_names[0])
            preset_cb = ttk.Combobox(
                container, textvariable=self.preset_var, values=preset_names,
                state="readonly", width=27, font=(FONT_FAMILY, 9)
            )
            preset_cb.grid(row=row_idx, column=1, sticky="ew", pady=(0, 8))
            preset_cb.bind("<<ComboboxSelected>>", self._apply_preset)
            row_idx += 1

        tk.Label(
            container, text=self.t("f_tier"), bg=BG_MAIN, fg=FG_MUTED,
            font=(FONT_FAMILY, 9), anchor="w"
        ).grid(row=row_idx, column=0, sticky="w", pady=4, padx=(0, 10))
        tier_frame = tk.Frame(container, bg=BG_MAIN)
        tier_frame.grid(row=row_idx, column=1, sticky="w", pady=4)
        self.tier_var = tk.StringVar(value=self.item.get("tier", "paid"))
        tk.Radiobutton(
            tier_frame, text=self.t("f_tier_free"), variable=self.tier_var, value="free",
            bg=BG_MAIN, fg=COLOR_FREE_FG, selectcolor=BG_CARD, activebackground=BG_MAIN,
            activeforeground=COLOR_FREE_FG, font=(FONT_FAMILY, 9)
        ).pack(side="left", padx=(0, 10))
        tk.Radiobutton(
            tier_frame, text=self.t("f_tier_paid"), variable=self.tier_var, value="paid",
            bg=BG_MAIN, fg=COLOR_PAID_FG, selectcolor=BG_CARD, activebackground=BG_MAIN,
            activeforeground=COLOR_PAID_FG, font=(FONT_FAMILY, 9)
        ).pack(side="left")
        row_idx += 1

        fields = [
            (self.t("f_name"), "name", str(self.item.get("name", ""))),
            (self.t("f_plan"), "plan", str(self.item.get("plan", ""))),
            (self.t("f_note"), "note", str(self.item.get("note", ""))),
            (self.t("f_remaining"), "remaining", fmt_num(self.item.get("remaining", 100))),
            (self.t("f_total"), "total", fmt_num(self.item.get("total", 100))),
            (self.t("f_unit"), "unit", str(self.item.get("unit", "%"))),
            (self.t("f_step"), "step", fmt_num(self.item.get("step", 5))),
            (self.t("f_reset_hours"), "reset_hours", fmt_num(self.item.get("reset_hours", 5))),
            (self.t("f_warn_threshold"), "warn_threshold", fmt_num(self.item.get("warn_threshold", 20))),
            (self.t("f_color"), "color", str(self.item.get("color", "#38BDF8"))),
            (self.t("f_url"), "url", str(self.item.get("url", ""))),
        ]

        self.entries = {}
        for label_text, key, default_val in fields:
            tk.Label(
                container, text=label_text, bg=BG_MAIN, fg=FG_MUTED,
                font=(FONT_FAMILY, 9), anchor="w"
            ).grid(row=row_idx, column=0, sticky="w", pady=3, padx=(0, 10))
            ent = tk.Entry(
                container, bg=BG_CARD, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
                relief="flat", font=(FONT_FAMILY, 9), width=30
            )
            ent.insert(0, default_val)
            ent.grid(row=row_idx, column=1, sticky="ew", pady=3, ipady=3)
            self.entries[key] = ent
            row_idx += 1

        rem_mins = ""
        if self.item.get("reset_at"):
            diff = self.item["reset_at"] - time.time()
            if diff > 0:
                rem_mins = str(int(diff // 60))
        tk.Label(
            container, text=self.t("f_countdown"), bg=BG_MAIN, fg=FG_MUTED,
            font=(FONT_FAMILY, 9), anchor="w"
        ).grid(row=row_idx, column=0, sticky="w", pady=3, padx=(0, 10))
        self.countdown_entry = tk.Entry(
            container, bg=BG_CARD, fg=FG_PRIMARY, insertbackground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9), width=30
        )
        self.countdown_entry.insert(0, rem_mins)
        self.countdown_entry.grid(row=row_idx, column=1, sticky="ew", pady=3, ipady=3)
        row_idx += 1

        btn_frame = tk.Frame(container, bg=BG_MAIN, pady=10)
        btn_frame.grid(row=row_idx, column=0, columnspan=2, sticky="ew")

        if on_delete:
            tk.Button(
                btn_frame, text=self.t("btn_delete"), bg="#7F1D1D", fg=FG_PRIMARY,
                activebackground="#991B1B", activeforeground=FG_PRIMARY,
                relief="flat", font=(FONT_FAMILY, 9), padx=10, pady=4,
                command=self._delete
            ).pack(side="left")

        tk.Button(
            btn_frame, text=self.t("btn_cancel"), bg=BG_BTN, fg=FG_PRIMARY,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9), padx=12, pady=4,
            command=self.destroy
        ).pack(side="right", padx=(6, 0))

        tk.Button(
            btn_frame, text=self.t("btn_save"), bg=ACCENT, fg=FG_PRIMARY,
            activebackground=ACCENT_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9, "bold"), padx=14, pady=4,
            command=self._save
        ).pack(side="right")

    def _apply_preset(self, _event=None):
        chosen = self.preset_var.get()
        for preset in PLAN_PRESETS:
            if preset["label"] == chosen:
                self.tier_var.set(preset["tier"])
                mapping = {
                    "name": preset["name"],
                    "plan": preset["plan"],
                    "remaining": fmt_num(preset["total"]),
                    "total": fmt_num(preset["total"]),
                    "unit": preset["unit"],
                    "step": fmt_num(preset["step"]),
                    "reset_hours": fmt_num(preset["reset_hours"]),
                    "color": preset["color"],
                    "url": preset["url"],
                }
                for key, val in mapping.items():
                    self.entries[key].delete(0, "end")
                    self.entries[key].insert(0, val)
                break

    def _save(self):
        try:
            name = self.entries["name"].get().strip()
            if not name:
                messagebox.showwarning(self.t("warn_title"), self.t("err_name_empty"), parent=self)
                return
            remaining = float(self.entries["remaining"].get().strip())
            total = float(self.entries["total"].get().strip())
            step = float(self.entries["step"].get().strip())
            reset_hours = float(self.entries["reset_hours"].get().strip())
            warn_threshold = float(self.entries["warn_threshold"].get().strip())
            if total <= 0:
                messagebox.showwarning(self.t("warn_title"), self.t("err_total_pos"), parent=self)
                return
        except ValueError:
            messagebox.showerror(self.t("err_title"), self.t("err_num"), parent=self)
            return

        self.item["name"] = name
        self.item["tier"] = self.tier_var.get()
        self.item["plan"] = self.entries["plan"].get().strip()
        self.item["note"] = self.entries["note"].get().strip()
        self.item["remaining"] = max(0.0, min(remaining, total))
        self.item["total"] = total
        self.item["unit"] = self.entries["unit"].get().strip() or "%"
        self.item["step"] = max(0.1, step)
        self.item["reset_hours"] = max(0.0, reset_hours)
        self.item["warn_threshold"] = max(0.0, min(100.0, warn_threshold))
        color = self.entries["color"].get().strip()
        self.item["color"] = color if color.startswith("#") and len(color) in (4, 7) else "#38BDF8"
        self.item["url"] = self.entries["url"].get().strip()

        if item_pct(self.item) > self.item["warn_threshold"]:
            self.item["alerted"] = False

        cd_str = self.countdown_entry.get().strip()
        if cd_str == "0":
            self.item["reset_at"] = None
        elif cd_str:
            try:
                mins = float(cd_str)
                self.item["reset_at"] = time.time() + mins * 60 if mins > 0 else None
            except ValueError:
                pass

        self.on_save(self.item)
        self.destroy()

    def _delete(self):
        if messagebox.askyesno(
            self.t("confirm_del_title"),
            self.t("confirm_del_msg", name=self.item["name"]),
            parent=self
        ):
            self.on_delete(self.item["id"])
            self.destroy()


class TokenBatonApp:
    def __init__(self, root):
        self.root = root
        self.locales = load_all_locales()
        self.lang = "zh-TW"
        self.topmost = True
        self.compact_mode = False
        self.opacity = 0.96
        self.items = []
        self.card_widgets = {}

        self.load_data()
        if self.lang not in self.locales:
            self.lang = "en"

        self.root.title(self.t("app_title"))
        self.root.configure(bg=BG_MAIN)
        self.root.minsize(330, 360)
        self.root.attributes("-topmost", self.topmost)
        self.root.attributes("-alpha", self.opacity)

        self._build_ui()
        self.render_cards()
        self.tick()

    def t(self, key, **kwargs):
        pack = self.locales.get(self.lang, self.locales["en"])
        raw = pack.get(key, self.locales["en"].get(key, key))
        try:
            return raw.format(**kwargs) if kwargs else raw
        except Exception:
            return raw

    def load_data(self):
        default_geom = "395x680+40+40"
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.lang = data.get("lang", "zh-TW")
                self.topmost = data.get("topmost", True)
                self.compact_mode = data.get("compact_mode", False)
                self.opacity = data.get("opacity", 0.96)
                self.items = data.get("items", [dict(i) for i in DEFAULT_ITEMS])
                for it in self.items:
                    it.setdefault("tier", "paid")
                    it.setdefault("plan", "")
                    it.setdefault("warn_threshold", 20.0)
                    it.setdefault("alerted", False)
                self.root.geometry(data.get("geometry", default_geom))
                return
            except Exception:
                pass
        self.items = [dict(i) for i in DEFAULT_ITEMS]
        self.root.geometry(default_geom)
        self.save_data()

    def save_data(self):
        payload = {
            "app": APP_NAME,
            "version": APP_VERSION,
            "lang": self.lang,
            "topmost": self.topmost,
            "compact_mode": self.compact_mode,
            "opacity": self.opacity,
            "geometry": self.root.geometry(),
            "items": self.items,
        }
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def append_history(self, entry):
        records = self.load_history()
        records.append(entry)
        records = records[-50:]
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(records, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _build_ui(self):
        for w in self.root.winfo_children():
            w.destroy()

        self.root.title(self.t("app_title"))

        bar = tk.Frame(self.root, bg=BG_HEADER, padx=10, pady=8)
        bar.pack(fill="x")

        tk.Label(
            bar, text=self.t("header_title"), bg=BG_HEADER, fg=FG_PRIMARY,
            font=(FONT_FAMILY, 10, "bold")
        ).pack(side="left")

        tk.Button(
            bar, text="＋", bg=ACCENT, fg=FG_PRIMARY,
            activebackground=ACCENT_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 9, "bold"), width=3,
            command=self.add_item
        ).pack(side="right", padx=(4, 0))

        tk.Button(
            bar, text=self.t("history"), bg=BG_BTN, fg=FG_PRIMARY,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 8), padx=6,
            command=lambda: HistoryDialog(self)
        ).pack(side="right", padx=(4, 0))

        self.btn_compact = tk.Button(
            bar, text=self.t("expand") if self.compact_mode else self.t("compact"),
            bg=ACCENT if self.compact_mode else BG_BTN, fg=FG_PRIMARY,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 8), padx=6,
            command=self.toggle_compact
        )
        self.btn_compact.pack(side="right", padx=(4, 0))

        self.btn_top = tk.Button(
            bar, text=self.t("pin"), bg=ACCENT if self.topmost else BG_BTN, fg=FG_PRIMARY,
            activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 8), padx=6,
            command=self.toggle_topmost
        )
        self.btn_top.pack(side="right", padx=(4, 0))

        sub = tk.Frame(self.root, bg=BG_MAIN, padx=10, pady=5)
        sub.pack(fill="x")

        lang_display_map = {
            f"{pack.get('_lang_name', code)} ({code})": code
            for code, pack in self.locales.items()
        }
        self._lang_map = lang_display_map
        current_label = next(
            (lbl for lbl, code in lang_display_map.items() if code == self.lang),
            list(lang_display_map.keys())[0]
        )
        self.lang_var = tk.StringVar(value=current_label)
        lang_cb = ttk.Combobox(
            sub, textvariable=self.lang_var, values=list(lang_display_map.keys()),
            state="readonly", width=14, font=(FONT_FAMILY, 8)
        )
        lang_cb.pack(side="left")
        lang_cb.bind("<<ComboboxSelected>>", self.on_lang_change)

        tk.Label(
            sub, text=self.t("opacity"), bg=BG_MAIN, fg=FG_MUTED, font=(FONT_FAMILY, 8)
        ).pack(side="left", padx=(10, 4))
        self.alpha_scale = tk.Scale(
            sub, from_=0.45, to=1.0, resolution=0.05, orient="horizontal",
            bg=BG_MAIN, fg=FG_MUTED, troughcolor=BG_CARD, highlightthickness=0,
            showvalue=False, length=75, command=self.on_alpha_change
        )
        self.alpha_scale.set(self.opacity)
        self.alpha_scale.pack(side="left")

        wrapper = tk.Frame(self.root, bg=BG_MAIN)
        wrapper.pack(fill="both", expand=True, padx=8, pady=(2, 8))

        self.canvas = tk.Canvas(wrapper, bg=BG_MAIN, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(wrapper, orient="vertical", command=self.canvas.yview)
        self.list_frame = tk.Frame(self.canvas, bg=BG_MAIN)

        self.list_frame.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas_window = self.canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width)
        )
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", lambda _e: self.canvas.yview_scroll(-1, "units"))
        self.root.bind_all("<Button-5>", lambda _e: self.canvas.yview_scroll(1, "units"))

    def _on_mousewheel(self, event):
        try:
            delta = -1 * int(event.delta / 120) if abs(event.delta) >= 120 else (-1 if event.delta > 0 else 1)
            self.canvas.yview_scroll(delta, "units")
        except Exception:
            pass

    def render_cards(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        self.card_widgets.clear()
        for item in self.items:
            self._create_card(item)

    def _create_card(self, item):
        iid = item["id"]
        card = tk.Frame(
            self.list_frame, bg=BG_CARD, padx=10, pady=7,
            highlightthickness=1, highlightbackground=BG_CARD
        )
        card.pack(fill="x", pady=4)

        top = tk.Frame(card, bg=BG_CARD)
        top.pack(fill="x")

        dot = tk.Canvas(top, width=10, height=10, bg=BG_CARD, highlightthickness=0)
        dot.create_oval(1, 1, 9, 9, fill=item.get("color", "#38BDF8"), outline="")
        dot.pack(side="left", padx=(0, 6))

        tk.Label(
            top, text=item["name"], bg=BG_CARD, fg=FG_PRIMARY,
            font=(FONT_FAMILY, 9, "bold")
        ).pack(side="left")

        is_free = item.get("tier", "paid") == "free"
        plan_txt = item.get("plan") or self.t("tier_free" if is_free else "tier_paid")
        tk.Label(
            top, text=plan_txt.upper(),
            bg=COLOR_FREE_BG if is_free else COLOR_PAID_BG,
            fg=COLOR_FREE_FG if is_free else COLOR_PAID_FG,
            font=(FONT_FAMILY, 7, "bold"), padx=4, pady=0
        ).pack(side="left", padx=(5, 0))

        if item.get("note") and not self.compact_mode:
            tk.Label(
                top, text=item["note"], bg=BG_CARD, fg=FG_MUTED,
                font=(FONT_FAMILY, 8)
            ).pack(side="left", padx=(5, 0))

        if not self.compact_mode:
            tk.Button(
                top, text="⚙", bg=BG_CARD, fg=FG_MUTED, activebackground=BG_BTN,
                activeforeground=FG_PRIMARY, relief="flat", font=(FONT_FAMILY, 9),
                padx=3, pady=0, command=lambda i=iid: self.edit_item(i)
            ).pack(side="right")

            if item.get("url"):
                tk.Button(
                    top, text="🌐", bg=BG_CARD, fg=FG_MUTED, activebackground=BG_BTN,
                    activeforeground=FG_PRIMARY, relief="flat", font=(FONT_FAMILY, 8),
                    padx=3, pady=0, command=lambda u=item["url"]: webbrowser.open(u)
                ).pack(side="right")

            tk.Button(
                top, text="↺", bg=BG_CARD, fg="#38BDF8", activebackground=BG_BTN,
                activeforeground=FG_PRIMARY, relief="flat", font=(FONT_FAMILY, 9, "bold"),
                padx=3, pady=0, command=lambda i=iid: self.reset_item(i)
            ).pack(side="right")

        timer_lbl = tk.Label(top, text="", bg=BG_CARD, fg="#FBBF24", font=(FONT_FAMILY, 8))
        timer_lbl.pack(side="right", padx=(0, 4))

        bar_h = 8 if self.compact_mode else 10
        bar_canvas = tk.Canvas(card, height=bar_h, bg=BAR_BG, highlightthickness=0, cursor="hand2")
        bar_canvas.pack(fill="x", pady=(6, 4))
        bar_canvas.bind("<Button-1>", lambda _e, i=iid: self.prompt_set_remaining(i))

        bottom = tk.Frame(card, bg=BG_CARD)
        bottom.pack(fill="x")

        val_lbl = tk.Label(
            bottom, text="", bg=BG_CARD, fg=FG_PRIMARY,
            font=(FONT_FAMILY, 9, "bold"), cursor="hand2"
        )
        val_lbl.pack(side="left")
        val_lbl.bind("<Button-1>", lambda _e, i=iid: self.prompt_set_remaining(i))

        relay_btn = tk.Button(
            bottom, text=self.t("handoff_btn"), bg="#1E3A8A", fg="#93C5FD",
            activebackground=ACCENT, activeforeground=FG_PRIMARY,
            relief="flat", font=(FONT_FAMILY, 8, "bold"), padx=6, pady=1,
            command=lambda i=iid: self.open_handoff(i)
        )
        relay_btn.pack(side="right", padx=(5, 0))

        if not self.compact_mode:
            step = item.get("step", 5)
            big_step = step * 2
            for label, delta in [
                (f"+{fmt_num(step)}", step),
                (f"-{fmt_num(big_step)}", -big_step),
                (f"-{fmt_num(step)}", -step),
            ]:
                tk.Button(
                    bottom, text=label, bg=BG_BTN, fg=FG_PRIMARY,
                    activebackground=BG_BTN_HOVER, activeforeground=FG_PRIMARY,
                    relief="flat", font=(FONT_FAMILY, 8), padx=5, pady=1,
                    command=lambda i=iid, d=delta: self.adjust_item(i, d)
                ).pack(side="right", padx=(3, 0))

        self.card_widgets[iid] = {
            "card": card,
            "bar": bar_canvas,
            "val_lbl": val_lbl,
            "timer_lbl": timer_lbl,
            "relay_btn": relay_btn,
        }
        bar_canvas.bind("<Configure>", lambda _e, i=iid: self.refresh_card(i))
        self.refresh_card(iid)

    def get_item(self, iid):
        for item in self.items:
            if item["id"] == iid:
                return item
        return None

    def refresh_card(self, iid):
        item = self.get_item(iid)
        w = self.card_widgets.get(iid)
        if not item or not w:
            return

        pct = item_pct(item)
        ratio = pct / 100.0
        thresh = float(item.get("warn_threshold", 20.0))
        is_low = thresh > 0 and pct <= thresh

        if is_low:
            bar_color = COLOR_DANGER
            w["card"].config(highlightbackground=COLOR_DANGER)
            w["relay_btn"].config(bg="#B91C1C", fg=FG_PRIMARY)
        elif pct <= max(35.0, thresh + 10.0):
            bar_color = COLOR_WARN
            w["card"].config(highlightbackground=BG_CARD)
            w["relay_btn"].config(bg="#1E3A8A", fg="#93C5FD")
        else:
            bar_color = item.get("color", "#38BDF8")
            w["card"].config(highlightbackground=BG_CARD)
            w["relay_btn"].config(bg="#1E3A8A", fg="#93C5FD")

        bar = w["bar"]
        bar.delete("all")
        bw = max(1, bar.winfo_width())
        bh = max(1, bar.winfo_height())
        fill_w = int(bw * ratio)
        if fill_w > 0:
            bar.create_rectangle(0, 0, fill_w, bh, fill=bar_color, outline="")

        unit = item.get("unit", "%")
        if unit == "%":
            text = self.t("remaining_pct", rem=fmt_num(item["remaining"]))
        else:
            text = self.t(
                "remaining_unit",
                rem=fmt_num(item["remaining"]),
                total=fmt_num(item["total"]),
                unit=unit,
                pct=f"{pct:.0f}",
            )
        w["val_lbl"].config(text=text, fg=bar_color if is_low else FG_PRIMARY)

        reset_at = item.get("reset_at")
        if reset_at:
            left = reset_at - time.time()
            w["timer_lbl"].config(text=f"⏳ {fmt_countdown(left)}" if left > 0 else "")
        else:
            w["timer_lbl"].config(text="")

    def _check_low_quota_alert(self, item):
        thresh = float(item.get("warn_threshold", 20.0))
        if thresh <= 0:
            return
        pct = item_pct(item)
        if pct <= thresh and not item.get("alerted", False):
            item["alerted"] = True
            self.save_data()
            self.root.bell()
            candidates = [it for it in self.items if it["id"] != item["id"]]
            candidates.sort(key=item_pct, reverse=True)
            LowQuotaAlertDialog(self, item, candidates)
        elif pct > thresh and item.get("alerted", False):
            item["alerted"] = False

    def adjust_item(self, iid, delta):
        item = self.get_item(iid)
        if not item:
            return
        new_rem = max(0.0, min(item["total"], item["remaining"] + delta))
        item["remaining"] = new_rem

        if delta < 0 and item.get("reset_hours", 0) > 0 and not item.get("reset_at"):
            item["reset_at"] = time.time() + item["reset_hours"] * 3600
        elif new_rem >= item["total"]:
            item["reset_at"] = None

        self.refresh_card(iid)
        self._check_low_quota_alert(item)
        self.save_data()

    def prompt_set_remaining(self, iid):
        item = self.get_item(iid)
        if not item:
            return
        val = simpledialog.askfloat(
            self.t("prompt_rem_title"),
            self.t(
                "prompt_rem_msg",
                name=item["name"],
                total=fmt_num(item["total"]),
                unit=item.get("unit", "%"),
            ),
            initialvalue=item["remaining"],
            minvalue=0.0,
            maxvalue=item["total"],
            parent=self.root,
        )
        if val is not None:
            item["remaining"] = val
            if val < item["total"] and item.get("reset_hours", 0) > 0 and not item.get("reset_at"):
                item["reset_at"] = time.time() + item["reset_hours"] * 3600
            elif val >= item["total"]:
                item["reset_at"] = None
            self.refresh_card(iid)
            self._check_low_quota_alert(item)
            self.save_data()

    def reset_item(self, iid):
        item = self.get_item(iid)
        if not item:
            return
        item["remaining"] = item["total"]
        item["reset_at"] = None
        item["alerted"] = False
        self.refresh_card(iid)
        self.save_data()

    def open_handoff(self, source_id, target_id=None):
        HandoffDialog(self, source_id, target_id)

    def add_item(self):
        new_item = {
            "id": str(uuid.uuid4())[:8],
            "name": "New AI",
            "tier": "free",
            "plan": "Free",
            "note": "",
            "remaining": 100.0,
            "total": 100.0,
            "unit": "%",
            "step": 5.0,
            "reset_hours": 24.0,
            "warn_threshold": 20.0,
            "alerted": False,
            "reset_at": None,
            "color": "#38BDF8",
            "url": "",
        }

        def save_new(saved):
            self.items.append(saved)
            self.save_data()
            self.render_cards()

        EditDialog(self, new_item, on_save=save_new)

    def edit_item(self, iid):
        item = self.get_item(iid)
        if not item:
            return

        def save_existing(updated):
            for idx, it in enumerate(self.items):
                if it["id"] == iid:
                    self.items[idx] = updated
                    break
            self.save_data()
            self.render_cards()

        def delete_existing(target_id):
            self.items = [it for it in self.items if it["id"] != target_id]
            self.save_data()
            self.render_cards()

        EditDialog(self, item, on_save=save_existing, on_delete=delete_existing)

    def on_lang_change(self, _event=None):
        code = self._lang_map.get(self.lang_var.get())
        if code and code != self.lang:
            self.lang = code
            self.save_data()
            self._build_ui()
            self.render_cards()

    def toggle_topmost(self):
        self.topmost = not self.topmost
        self.root.attributes("-topmost", self.topmost)
        self.btn_top.config(bg=ACCENT if self.topmost else BG_BTN)
        self.save_data()

    def toggle_compact(self):
        self.compact_mode = not self.compact_mode
        self.btn_compact.config(
            text=self.t("expand") if self.compact_mode else self.t("compact"),
            bg=ACCENT if self.compact_mode else BG_BTN
        )
        self.render_cards()
        self.save_data()

    def on_alpha_change(self, val):
        self.opacity = float(val)
        self.root.attributes("-alpha", self.opacity)
        self.save_data()

    def tick(self):
        now = time.time()
        changed = False
        for item in self.items:
            reset_at = item.get("reset_at")
            if reset_at:
                if now >= reset_at:
                    item["remaining"] = item["total"]
                    item["reset_at"] = None
                    item["alerted"] = False
                    changed = True
                self.refresh_card(item["id"])
        if changed:
            self.save_data()
        self.root.after(1000, self.tick)

    def on_close(self):
        self.save_data()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = TokenBatonApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
