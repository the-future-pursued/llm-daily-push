#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每天把合并后的《期末复习 × AI学习》当天计划推到微信（Server酱）。

数据源只有同目录的 tasks.json：
  · 2026-12-20 至 2027-01-13：五门课期末复习任务 + AI学习线轻任务/让位说明
  · 2027-01-14 至 2027-06-20：AI学习计划每日任务（P0收尾 → P1 → P2 → P3 → P4）

用法：
    python daily_push.py                  # 推送北京时间“今天”的计划
    python daily_push.py --dry-run        # 只打印标题和正文，不发送
    python daily_push.py --date 2026-12-21 --dry-run
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAN_FILE = HERE / "tasks.json"
API_TMPL = "https://sctapi.ftqq.com/{key}.send"


def beijing_today() -> date:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Shanghai")).date()
    except Exception:
        return datetime.now(timezone(timedelta(hours=8))).date()


def read_key() -> str:
    key = os.environ.get("SERVERCHAN_SENDKEY", "").strip()
    if key.startswith("SCT") and len(key) >= 20:
        return key
    f = HERE / "key.txt"
    if f.exists():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if line.startswith("SCT") and len(line) >= 20:
                return line
    return ""


def load_plan() -> dict:
    data = json.loads(PLAN_FILE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("days"), list):
        raise ValueError("tasks.json 格式错误：需要 days 数组")
    return data


def clip(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def push_title(day: dict) -> str:
    base = f"{day['month']}/{day['day']} {day['weekday']}"
    tasks = day["tasks"]
    exams = [t for t in tasks if t["kind"] in ("exam", "quiz")]
    review = [t for t in tasks if t["kind"] not in ("ai", "exam", "quiz")]
    ai_active = [t for t in tasks if t["kind"] == "ai" and t.get("ai_kind") == "active"]
    ai_rest = [t for t in tasks if t["kind"] == "ai" and t.get("ai_kind") == "rest"]
    bits = []
    if exams:
        bits.append(exams[0]["title"])
    elif review:
        bits.append("期末复习")
    if ai_active:
        bits.append("AI学习")
    elif ai_rest and not review:
        bits.append("春节休息")
    if not bits:
        bits.append("今日计划")
    return clip(base + " · " + " + ".join(bits), 32)


def build_message(plan: dict, day: dict) -> tuple[str, str]:
    title = push_title(day)
    lines = [f"**{day['month']}月{day['day']}日 {day['weekday']}｜{day['title']}**", ""]
    tasks = day["tasks"]
    exams = [t for t in tasks if t["kind"] in ("exam", "quiz")]
    if exams:
        lines.append("### ⏰ 考试 / 小测提醒")
        for t in exams:
            lines.append(f"- **{t['time']}｜{t['title']}**")
            if t.get("detail"):
                lines.append(f"  {t['detail']}")
        lines.append("")

    review = [t for t in tasks if t["kind"] not in ("ai", "exam", "quiz")]
    if review:
        lines.append("### 📚 期末复习线")
        for t in review:
            tag = t["subject"]
            display_title = t["title"]
            if display_title.startswith(tag + "｜"):
                display_title = display_title[len(tag) + 1 :]
            prefix = f"- **{t['time']}｜{tag}** {display_title}"
            if t["kind"] == "class":
                lines.append(prefix)
            elif t["kind"] == "rest":
                lines.append(f"- *{t['time']}｜休整* {display_title}" + (f"：{t['detail']}" if t.get("detail") else ""))
            else:
                lines.append(prefix)
                if t.get("detail"):
                    lines.append(f"  {t['detail']}")
        lines.append("")

    ai_rows = [t for t in tasks if t["kind"] == "ai"]
    for t in ai_rows:
        lines.append("### 🤖 AI学习线")
        if t.get("ai_kind") == "paused":
            lines.append(f"- **今日让位/暂停：** {t['title']}")
            if t.get("detail"):
                lines.append(f"  {t['detail']}")
        elif t.get("ai_kind") == "rest":
            lines.append(f"- **休息日：** {t['title']}，不排学习任务。")
            if t.get("detail"):
                lines.append(f"  {t['detail']}")
        else:
            lines.append(f"- **今日任务：** {t['title']}")
            if t.get("detail"):
                lines.append(f"  {t['detail']}")
        lines.append("")

    day_no = day["day_number"]
    total = plan["total_days"]
    lines.append("---")
    lines.append(f"计划第 **{day_no}/{total}** 天 · 完成后在打卡表日期旁打一个勾。")
    return title, "\n".join(lines).strip()


def send(key: str, title: str, desp: str) -> None:
    data = urllib.parse.urlencode({"title": title, "desp": desp}).encode("utf-8")
    req = urllib.request.Request(
        API_TMPL.format(key=key),
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        body = resp.read().decode("utf-8", "replace")
    try:
        code = json.loads(body).get("code")
    except Exception:
        code = None
    if code != 0:
        # 不回显 key；仅给出 Server酱 的原始返回，便于在 Actions 日志定位。
        raise RuntimeError(f"Server酱返回异常: {clip(body, 500)}")
    print("推送成功:", clip(body, 300))


def main() -> int:
    ap = argparse.ArgumentParser(description="推送当天的期末复习 + AI学习计划")
    ap.add_argument("--dry-run", action="store_true", help="只打印标题和正文，不发送")
    ap.add_argument("--date", default=None, help="指定日期 YYYY-MM-DD（默认北京时间今天）")
    args = ap.parse_args()

    try:
        plan = load_plan()
    except Exception as exc:
        print(f"读取 {PLAN_FILE.name} 失败：{exc}", file=sys.stderr)
        return 2

    today = date.fromisoformat(args.date) if args.date else beijing_today()
    iso = today.isoformat()
    day = next((d for d in plan["days"] if d["date"] == iso), None)
    if day is None:
        start, end = plan["start"], plan["end"]
        title = f"{today.month}/{today.day} · 学习计划已结束"
        desp = f"合并学习计划周期为 **{start} 至 {end}**，今天（{iso}）没有排期。"
        if iso < start:
            title = f"{today.month}/{today.day} · 学习计划尚未开始"
            desp = f"合并学习计划将于 **{start}** 开始，今天（{iso}）暂无任务。"
        if args.dry_run:
            print("=" * 52); print("标题:", title); print("-" * 52); print(desp); print("=" * 52)
            return 0
        key = read_key()
        if not key:
            print("没读到 SendKey：请设置环境变量 SERVERCHAN_SENDKEY 或本地 key.txt。", file=sys.stderr)
            return 2
        send(key, title, desp)
        return 0

    title, desp = build_message(plan, day)
    if args.dry_run:
        print("=" * 52)
        print("标题:", title)
        print("-" * 52)
        print(desp)
        print("=" * 52)
        return 0

    key = read_key()
    if not key:
        print("没读到 SendKey：GitHub Actions 需配置 secret SERVERCHAN_SENDKEY；本地可放 key.txt。", file=sys.stderr)
        return 2
    try:
        send(key, title, desp)
    except Exception as exc:
        print(f"推送失败：{type(exc).__name__}: {clip(str(exc), 500)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
