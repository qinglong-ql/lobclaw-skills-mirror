# `config/`

This directory contains ClawSkills configuration files (primarily `config/clawskills.json`) that control discovery, canonicalization, validation gates, and defaults.

## Contents

| Path | Purpose |
|---|---|
| `clawskills.json` | Master runtime configuration (domains, canonicalization, quality gates, license policy, env surface, journal API keys). |
| `autopilot.example.json` | Autopilot supervisor config template (used by `clawskills autopilot-init`). |
| `autopilot_schedule.safe.example.json` | Safe scheduler template (low-risk tools only). |
| `autopilot_schedule.full.example.json` | Full scheduler template (includes medium-risk tools; requires explicit allowlist). |
| `report_schedule.example.json` | Example report scheduler config for `clawskills report-scheduler`. |
| `解析.md` | Notes about the config surface (debugging pointers). |

## Key files (details)

- `clawskills.json`: master runtime config used by `core/config.py`.
  - Defines `domain_config` (seed URLs + GitHub/forum queries)
  - Defines `canonicalization` rules (URL normalization before hashing)
  - Defines validation/quality gates and license policy defaults
  - Lists supported environment variables in the `env` section (used as a reference + optional overrides)
  - Defines `journal_api` for crawler-only publisher keys such as `springer_api_key` and `ncbi_api_key`

## Common changes

- Add or tune domain seeds under `domain_config.<domain>.web_urls`.
- Adjust GitHub discovery under `domain_config.<domain>.github` (query, min stars, pushed-after).
- Tune forum discovery under `domain_config.<domain>.forum`.
- Add URL normalization rules under `canonicalization` to improve dedupe stability.

## Autopilot templates

- `autopilot.example.json`: Autopilot supervisor config template (used by `clawskills autopilot-init`).
- `autopilot_schedule.safe.example.json`: Safe scheduler template (low-risk tools only).
- `autopilot_schedule.full.example.json`: Full scheduler template (includes medium-risk tools like planner/evolve; requires explicit allowlist in the schedule).

See the root README for end-to-end usage: `../README.md`.
