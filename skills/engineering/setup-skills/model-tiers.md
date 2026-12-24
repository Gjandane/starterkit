# Model Tiers

Tickets record a Model tier (`light`, `standard`, `heavy` or `exacting`), never a model name or an effort. This table maps each tier to a model and a reasoning effort per harness. Edit it when a model is renamed.

| Tier       | For                                                  | Claude Code       | Claude Code effort | Codex           | Codex effort |
| ---------- | ---------------------------------------------------- | ----------------- | ------------------ | --------------- | ------------ |
| `light`    | mechanical work                                      | `claude-opus-5-6` | `low`              | `gpt-6.2-sol`   | `high`       |
| `standard` | general work, the default                            | `claude-opus-5-6` | `medium`           | `gpt-6.3-astra` | `medium`     |
| `heavy`    | difficult work                                       | `claude-opus-5-6` | `medium`           | `gpt-6.3-astra` | `high`       |
| `exacting` | many constraints or things to track at the same time | `claude-opus-5-6` | `xhigh`            | `gpt-6.3-astra` | `xhigh`      |

Set both the model and the effort on every session or sub-agent started at a tier. A Claude Code sub-agent call takes only a family name: pass `opus`, which keeps the session's own Opus version when the session runs Opus.
