<img src="plugins/swarm-board/assets/icon.png" width="80" alt="Swarm Board">

# Swarm Board

English · [简体中文](README.zh-CN.md)

Swarm Board lets Codex agents pick up work and exchange findings while a task is in progress. A lead defines the goal, starts the workers, and verifies the result. Workers share a temporary SQLite database on the same machine.

## Install

Choose one method. To install the plugin from this repository's Codex marketplace, run both commands.

```sh
codex plugin marketplace add Jasonshaojs509/swarm-board
codex plugin add swarm-board@swarm-board-tools
```

Alternatively, install just the skill for Codex with the skills CLI.

```sh
npx skills add Jasonshaojs509/swarm-board --skill swarm-board -a codex -g
```

For an offline installation from the [release](https://github.com/Jasonshaojs509/swarm-board/releases/tag/v0.1.0), extract the marketplace ZIP. From the directory containing `.agents/` and `plugins/`, run `codex plugin marketplace add "$PWD"` followed by `codex plugin add swarm-board@swarm-board-tools`. Keep that directory in place.

## Try it

Start a new Codex session and give the team a small task.

```text
$swarm-board Have two agents design a paginated response and review how a client recognizes a full final page. Show the handoff. Do not edit project files.
```

For example, a reviewer might notice that page two contains two items whether the dataset has four or five records. The reviewer can hand that case directly to the designer. A response with `next_page: null` for four records and `next_page: 3` for five lets the client tell those cases apart.

## Requirements and limits

- Use a host with subagent tools, Python 3 with `sqlite3`, and a local temporary directory shared by the workers. If the board is unavailable, the lead can relay messages. Without subagents, the lead works alone and reports that limitation.
- Each worker reads messages at synchronization points. A post cannot wake a sleeping agent.
- File claims coordinate exact paths among cooperating agents. They do not prevent other processes from editing files. Actor names are not authenticated.
- The board stores the workspace path, task descriptions, file names, messages and evidence. Keep sensitive data out of the board. The lead normally cleans it up on completion. Interrupted runs may leave a temporary database behind.

See [the skill](plugins/swarm-board/skills/swarm-board/SKILL.md) for the command reference and [the helper](plugins/swarm-board/skills/swarm-board/scripts/board.py) for the implementation.

## License and origin

Released under the [MIT License](LICENSE). This independent adaptation of the `swarm` workflow credits [am-will/swarms](https://github.com/am-will/swarms). This version adds the SQLite coordination tool, worker protocol and Codex plugin packaging.
