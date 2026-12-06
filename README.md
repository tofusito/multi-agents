# Multi Agents

**Talk to your coding assistant normally; a small agent system sends each piece of work to the cheapest model that can do it.**

> **ES:** Configuración de agentes para OpenCode y Claude Code que reparte el trabajo por coste: lo fácil a un modelo barato, lo normal a uno estándar y lo arriesgado a uno fuerte, solo con tu aprobación.

Six agent definitions, a set of on-demand skills and one install script for [OpenCode](https://opencode.ai) and Claude Code. The goal is to keep model cost, context size and risk under control without making the human manage any of it.

## How requests are routed

```mermaid
flowchart TD
  R[User request] --> T{How big is it?}
  T -->|Simple, 1 step| P[Primary agent answers directly]
  T -->|Moderate or complex, or user asks for a plan| PL[planner: writes a plan]
  PL --> A{User approves?}
  A -->|No| PL
  A -->|Yes| O[orchestrator]
  O -->|discovery, logs, summaries| L2[worker-lite]
  O -->|implementation, tests, debugging| S2[worker-standard]
  O -.->|architecture, security, subtle bugs: asks first| H[worker-heavy]
```

The orchestrator never edits files itself, and its permission to call `worker-heavy` is set to `ask`: the expensive model runs only after explicit approval.

## Agents

| Agent | Default model tier | Role |
|---|---|---|
| `worker-lite` | Lite (Haiku class) | Read-only work: file lookup, logs, summaries |
| `worker-standard` | Standard (Sonnet class) | Implementation, debugging, tests, refactors |
| `worker-heavy` | Heavy (Opus class) | Architecture, security, subtle bugs, high-risk decisions |
| `planner` | Standard | Writes a plan and waits for the user's approval |
| `orchestrator` | Standard | Executes an approved plan with the cheapest capable worker |
| `agent-manager` | Lite | Creates and updates agents, skills and global config |

Models are placeholders (`{{MODEL_LITE}}`, `{{MODEL_STANDARD}}`, `{{MODEL_HEAVY}}`) that `distribute.sh` fills in, so the same definitions work with any provider.

## Skills

Knowledge modules loaded on demand, with no model or permissions of their own:

| Skill | Use for |
|---|---|
| `git-workflow` | Branch naming, conventional commits, PR rules, `gh` CLI |
| `code-review` | Per-change analysis, review checklist, LGTM/Block verdict |
| `documentation` | Structured Markdown notes for a knowledge base |
| `claude-api` | Claude API patterns, prompt caching, tool use, cost |
| `agent-creator` | Design and write new agent files |
| `skill-creator` | Design and write new skill files |

## Pilot result (2026-04-26)

One small routing test in OpenCode with OpenAI models (`gpt-5.4-mini` lite, `gpt-5.4` standard, `gpt-5.5` heavy): three read-only tasks on this repository, **7 worker calls in total**.

| Worker | Calls | Input tokens | Output tokens | Cache read |
|---|---:|---:|---:|---:|
| `worker-lite` | 3 | 3.4K | 111 | 13.3K |
| `worker-standard` | 4 | 12.3K | 575 | 15.4K |
| `worker-heavy` | 0 | 0 | 0 | 0 |

What it shows: in this run, all delegated work stayed on the lite and standard tiers, and the heavy model was never needed. It does **not** show a dollar saving: OpenCode reported $0.00 for that OAuth session, so no spend was measured. Full write-up: [Model Routing Efficiency Report](./opencode/reports/model-routing-efficiency-2026-04-26.md).

### Measure it yourself

[`scripts/routing_savings.py`](./scripts/routing_savings.py) turns measured worker tokens into a cost estimate against all-standard and all-heavy baselines:

```bash
cp opencode/reports/prices.template.json prices.json   # fill in current USD per 1M tokens
python3 scripts/routing_savings.py opencode/reports/pilot-2026-04-26.tokens.json prices.json
```

To measure your own run, export the token counts per worker from your OpenCode sessions into the same JSON shape as [`pilot-2026-04-26.tokens.json`](./opencode/reports/pilot-2026-04-26.tokens.json).

## Limitations

- **Tiny sample.** One pilot, one day, 7 calls, 3 read-only tasks. It is a smoke test of the routing, not a benchmark.
- **No dollar figure measured.** Any saving percentage depends on the prices you plug in and on the baseline you pick.
- **The heavy route was not exercised.** A `worker-heavy` test stopped at the approval prompt, as designed, so its cost and quality are untested.
- **Quality not measured.** The pilot checked which worker ran, not whether the cheaper worker's answer was as good.
- **Different models than the defaults.** The pilot used OpenAI models; `distribute.sh` defaults to Claude models via GitHub Copilot.
- **Routing is prompt-based.** The size of a task is judged by the model following the instructions, so it can misroute.

## Install

```bash
# First time (OpenCode config + AGENTS.md)
./opencode/scripts/install.sh

# Sync agents, skills and commands (run after any change)
./distribute.sh

# OpenCode only or Claude Code only
./distribute.sh --opencode-only
./distribute.sh --claude-only
```

### Model overrides

The defaults use GitHub Copilot model IDs. Override them with environment variables:

```bash
MODEL_LITE=openai/gpt-4o-mini MODEL_STANDARD=openai/gpt-4o MODEL_HEAVY=openai/o3 ./distribute.sh
```

| Placeholder | Default |
|---|---|
| `{{MODEL_LITE}}` | `github-copilot/claude-haiku-4.5` |
| `{{MODEL_STANDARD}}` | `github-copilot/claude-sonnet-4.6` |
| `{{MODEL_HEAVY}}` | `github-copilot/claude-opus-4.6` |

### Claude Code

Copy `claude/CLAUDE.md` into your project:

```bash
cp claude/CLAUDE.md /path/to/your-project/CLAUDE.md
```

`distribute.sh` syncs the slash commands in `claude/commands/` to `~/.claude/commands/`.

## Repository layout

```text
multi-agents/
├── agents/          # Tool-agnostic agent definitions (model placeholders)
├── skills/          # Reusable knowledge modules loaded on demand
├── opencode/        # OpenCode config, the first pilot and its report
├── claude/          # Claude Code config (CLAUDE.md, commands)
├── scripts/         # routing_savings.py
└── distribute.sh    # Sync agents, skills and commands to OpenCode / Claude Code
```

## Status

Research project. See [LICENSE](./LICENSE).
