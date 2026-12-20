# 每日学习推送（GitHub Actions → Server酱 → 微信）

这个仓库原来是「LLM 12周计划」的自动推送。自 **2026-12-20** 起，推送数据已改为与本地
`D:\期末考试规划清单\五门课期末每日复习打卡表.html` 同步的合并计划：

- **2026-12-20 → 2027-01-13**：五门课期末复习（先知识清单，再练题）＋ AI 学习计划的轻任务/让位说明；
- **2027-01-14 → 2027-06-20**：AI 学习计划每日任务（P0 收尾 → P1 → P2 → P3 → P4）；
- 共 **183 天**，每天一个日期条目，所有任务由 HTML 自动导出到 `tasks.json`。

## 文件

| 文件 | 作用 |
|---|---|
| `tasks.json` | 唯一数据源：183天的日期、阶段/周主题、全部复习任务和AI任务 |
| `daily_push.py` | 读取 `tasks.json`，取北京时间当天，拼成 Server酱 Markdown 并推送 |
| `.github/workflows/daily.yml` | GitHub 定时器，保持原有 cron 与 `workflow_dispatch` |

旧的 `math.json`、`cet6.json`、`supplement_28.json` 已到期且不再被脚本读取，已从仓库移除；需要历史数据可在 Git 历史中找回。

## 推送规则

- 考试/小测日：标题优先显示考试名，正文开头单列 `⏰ 考试 / 小测提醒`；
- 期末周：列出当天所有复习任务（时间、科目、标题、说明）；
- AI 行：`active` 是今日AI任务，`paused` 表示期末周AI让位、不新增任务，`rest` 表示春节休息；
- `2027-01-14` 至 `17` 已按 P0 第7周目标校正：RAG41–45、准备20–30份语料、试解析5份、P0收尾；
- 计划期外运行会推送“尚未开始/已结束”，不会发空消息。

## 测试

```powershell
cd D:\面试\每日推送
$env:PYTHONIOENCODING='utf-8'
python daily_push.py --dry-run --date 2026-12-21
python daily_push.py --dry-run --date 2027-01-14
```

GitHub 上：`Actions → daily-push → Run workflow` 手动测试一次；定时任务仍由原来的 secret
`SERVERCHAN_SENDKEY` 提供 key，不需要改 secret。

## 以后怎样更新

1. 先改 `D:\期末考试规划清单\五门课期末每日复习打卡表.html`；
2. 从该 HTML 重新导出 `tasks.json`（保持 `date / weekday / title / tasks[{time,subject,kind,title,detail}]` 结构）；
3. 提交并推送 `tasks.json` 到本仓库 `main` 分支即可，`daily_push.py` 与 workflow 不需要动。

> GitHub Actions 的 `schedule` 可能延迟；本仓库沿用原来的 `cron: "47 19 * * *"` 与手动运行入口，未改动任何 secret。
