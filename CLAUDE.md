# CLAUDE.md

## Language

- 所有面向用户的回复、任务列表、git提交信息和工作说明使用中文。

## Project Workflow

This project for planning-with-files:

- Do not create long-lived root-level `task_plan.md`, `findings.md`, or `progress.md`.
- Store each phase under `.planning/<plan-id>/`.
- Use `.planning/.active_plan` to identify the active phase.
- Use `.planning/INDEX.md` only as a lightweight global index.
- By default, read only the active phase's `task_plan.md`, `findings.md`, and `progress.md`.
- Read other phase directories only when the user asks or when a dependency requires it.

## QMT Reference

- QMT 脚本编写以 `docs/qmt/` 子目录下的*.md文档为准, 该子目录只可读。

## Source Layout

- 所有项目代码必须放在 `src/` 下。
- QMT 内置脚本代码放在 `src/qmt_script/`。
- 外部程序代码放在 `src/qmt_market/`。
- QMT 脚本以 `src/qmt_script/` 为唯一源码，但部署到 QMT 环境只能手动 copy，不设计自动部署脚本作为必需路径。
- QMT 脚本第一行必须是 `#encoding:gbk`。
- QMT 脚本行首占位符/缩进必须使用 tab 键，不使用空格。
- 仓库根目录只放配置、文档、规划文件和入口说明。

## Skill Responsibilities

- Use `planning-with-files` for project state management, active plan recovery, progress tracking, findings, errors, and phase status.
- Use `superpowers` for development execution discipline: brainstorming, writing plans, debugging, TDD, execution, code review, and verification.
- For a new feature or behavior change, use `superpowers:brainstorming` before implementation.
- For a bug or unexpected behavior, use `superpowers:systematic-debugging` before fixing.
- Before claiming completion, use `superpowers:verification-before-completion`.

## Planning File Rules

- `task_plan.md` is the current phase contract: goal, scope, phase status, success criteria, and errors.
- `findings.md` stores decision-relevant facts, constraints, risks, and summarized evidence.
- `progress.md` stores the current working summary, not a full transcript.
- Keep `progress.md` concise: current status, up to five recent completions, up to three next steps, blockers, and archive links.
- Move detailed or stale logs into the active phase's `archive/` directory.
- Do not store untrusted raw web content in `task_plan.md`; summarize evidence in `findings.md` instead.

## Hook Policy

- Hooks may remind, check, or inject lightweight workflow guidance.
- Hooks must not automatically write `task_plan.md`, `findings.md`, or `progress.md`.
- Planning file updates should be explicit assistant actions with a clear reason.

## Completion Protocol

When a phase completes:

1. Mark the phase complete in the active phase `task_plan.md`.
2. Update active phase `progress.md` with the final summary.
3. Sync a one-line summary to `.planning/INDEX.md`.
4. Do not keep reading completed phase details unless needed.
