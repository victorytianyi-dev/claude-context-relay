# claude-context-relay（换对话接力）

**在合适的时候让 Claude Code 换新对话，又不丢进度，从而少花 token。**

[English](README.md)

一位重度用户（Claude Code，几乎全用 Opus）用了一周：每一步平均带着的对话长度从 **21.2 万降到 12.1 万 token（−43%）**，每天的估算花费降了 **24%**。干的活并没有变少：每天的步数多了 7%，输出多了 41%。[详细数据 →](docs/results.md)

## 为什么能省

Claude 每走一步，都要把整段对话重新发一遍。所以大致是：

> **消耗 ≈ 步数 × 每一步带着的对话长度**

对话一长，花费就悄悄上去了。改之前的记录里，**53% 的步带着超过 20 万 token，这些步占了 64% 的花费**，大部分是在反复重读当前这一步用不上的旧对话。

自动压缩能缓解，但会丢细节。在一段真实的长对话上测过：自动压缩后，15 个追问答对 12 个，丢的是试错过程和具体参数；用交接单开新对话，15 个全答对。

大家不换对话，一是看不到对话有多长，二是怕换了接不上。这个项目把这两件事都解决了。

## 包含什么

1. **测真实对话长度的钩子**（`hooks/context-reminder.py`）。你每发一条消息，它从记录里读最近一次的 token 用量，告诉 Claude 一行 `[对话长度] 🟡 约 14 万 token`。一轮干活中途超过档位时也会再报一次。
2. **让 Claude 每条回复末尾写提醒的规则**（`rules/CLAUDE.zh.md`）：
   - 🟢 13 万以下：继续在这里聊。
   - 🟡 13 万以上：这一步做完适合换。
   - 🔴 18 万以上且事情没做完：先写交接单，再提醒你换。
   - ✅ 长对话里事情已经做完：下一件事开新对话，不用交接。
3. **交接技能 `handoff`**（`skills/handoff/SKILL.md`）。Claude 把进度写到 `~/.claude/handoffs/<任务名>.md`：目标、已定的事、已完成、下一步、关键文件、**试过但不行的做法**、**关键参数的准确值**。新对话里发一句「接着做 <任务名>」就能接上。
4. **可选的配套做法**：
   - `researcher`（Sonnet）和 `runner`（Haiku）两个子代理，机械的多步活交给它们，不占主对话。
   - 规则里的几个习惯：长输出写进文件再取需要的部分，看图先缩小，互不依赖的调用一次发出。
5. **统计工具**（`tools/token_report.py`），在自己电脑上对比前后用量，数据不出本机。

回复末尾的样子：

```
🟡 对话有点长了（约 15 万），这一步做完适合换新对话。想换就发「写个交接」。
```

## 安装

需要 Claude Code 和 Python 3.8+（macOS 或 Linux；Windows 用 WSL，或者自己改 `settings.json` 里的钩子命令）。

```bash
git clone https://github.com/victorytianyi-dev/claude-context-relay.git
cd claude-context-relay
python3 install.py --lang zh --dry-run   # 先看会改哪些地方
python3 install.py --lang zh             # 中文提醒
```

装在 `~/.claude/`，对所有项目生效：复制钩子、技能和子代理，在 `~/.claude/CLAUDE.md` 末尾加一段带标记的规则，在 `~/.claude/settings.json` 里登记钩子。改动之前，所有会被改的文件都先备份到 `~/.claude/backups/context-relay-<时间>/`。装完开一个新对话就生效。

| 参数 | 作用 |
|---|---|
| `--lang zh` | 中文提醒和规则 |
| `--no-agents` | 不装 researcher / runner 子代理 |
| `--compact-window 260000` | 同时设置 `autoCompactWindow`，让自动压缩别等到对话太长才触发（见[数据](docs/results.md#auto-compaction-threshold)） |
| `--uninstall` | 卸载它加的所有东西（先备份） |

档位可以在 `settings.json` 的 `env` 里改：`CONTEXT_RELAY_YELLOW`（默认 130000）、`CONTEXT_RELAY_RED`（默认 180000）、`CONTEXT_RELAY_SKIP_DIRS`（不想提醒的路径片段，用冒号分隔，比如多智能体群聊的工作目录）。

## 测你自己的前后对比

装上用一周，然后运行：

```bash
python3 tools/token_report.py --split 2026-12-12 --days 7 --daily
```

`--split` 填你安装的那天。默认不算安装当天和今天。美元数是按官方 API 标价折算的统一尺子，订阅用户实际不按这个付钱，但额度的消耗是同样的比例。

## 档位怎么定

- 我们开局（系统提示、工具、技能、CLAUDE.md）大约 8 万。13 万表示已经做了一段正经活，18 万表示离自动压缩还有一段距离。
- 如果你装的东西少、开局小，可以两个都调低，比如 10 万 / 15 万。
- 🔴 的用意是赶在自动压缩**之前**换，那时还有足够空间写好交接单。

## 常见问题

**开新对话不也要花 token 吗？** 要。新对话的第一步会把开局内容（我们约 8 万）写进缓存一次，按 Opus 标价大约 0.5 美元。之后每一步都比在长对话里便宜，因为一步的花费和它带着的长度成正比：一步 22 万约等于两步 11 万。

**会不会干到一半老打断我？** 🟡 只说一句，接着干活。只有 🔴 而且事情没做完时，才会先写交接单。

**会不会改变 Claude 回答的方式？** 只多了最后一行提醒，再加上规则里那几个习惯。规则就是 `~/.claude/CLAUDE.md` 里 `claude-context-relay` 标记之间的文字，可以随便改。

## 许可

MIT
