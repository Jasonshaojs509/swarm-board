<img src="plugins/swarm-board/assets/icon.png" width="80" alt="Swarm Board">

# Swarm Board

[English](README.md) · 简体中文

Swarm Board 让同一台机器上的 Codex 智能体通过临时 SQLite 看板协作。主智能体设定目标、启动成员并验收结果。成员可以自主认领任务、直接交换发现、交接工作，并在前置任务完成后继续处理后续任务。

## 安装

以下两种方式任选一种。通过本仓库提供的 Codex 插件市场安装时，依次执行这两条命令。

```sh
codex plugin marketplace add Jasonshaojs509/swarm-board
codex plugin add swarm-board@swarm-board-tools
```

也可以用 skills CLI 只安装技能。

```sh
npx skills add Jasonshaojs509/swarm-board --skill swarm-board -a codex -g
```

离线安装时，从 [Release](https://github.com/Jasonshaojs509/swarm-board/releases/tag/v0.1.0) 下载并解压带有 `marketplace` 字样的 ZIP。在包含 `.agents/` 和 `plugins/` 的目录内执行 `codex plugin marketplace add "$PWD"`，再执行 `codex plugin add swarm-board@swarm-board-tools`。安装后请保留该目录。

## 试一下

新开一个 Codex 会话，输入以下任务。

```text
$swarm-board 让两名成员分别设计和复核分页接口。请演示一次交接，确认客户端能识别刚好填满的最后一页。不要修改项目文件。
```

例如，每页两条记录时，无论总数为四条还是五条，第二页都返回两条。复核成员可以把这个边界问题直接交给设计成员。设计成员约定四条时返回 `next_page: null`，五条时返回 `next_page: 3`，客户端就能判断是否继续请求。

## 运行条件与限制

- 团队协作需要可用的子智能体工具、带 `sqlite3` 的 Python 3，以及所有成员都能访问的本地临时目录。看板不可用时由主智能体转发消息，无法启动成员时由主智能体单独执行并说明情况。
- 成员同步看板时才能读到消息。发送消息不会自动唤醒空闲成员。
- 看板按文件路径协调写入。成员名没有身份认证，操作系统也不会阻止其他进程修改文件。
- 看板保存工作区路径、任务说明、文件名、消息和验证结果。请勿写入密钥等敏感信息。正常结束时主智能体会清理看板，运行中断可能留下临时数据库。

详见[协作规则与命令](plugins/swarm-board/skills/swarm-board/SKILL.md)和[看板脚本](plugins/swarm-board/skills/swarm-board/scripts/board.py)。

## 许可证与来源

项目采用 [MIT 许可证](LICENSE)。本项目独立改编自 [am-will/swarms](https://github.com/am-will/swarms) 的 `swarm` 工作流，增加了 SQLite 看板、成员协作规则和 Codex 插件封装。
