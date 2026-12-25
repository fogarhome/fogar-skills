# fogar-skills

Shared agent skills for every Fogar repository. Each repo carries its own copy in
`.claude/skills/`, so any agent working on it (Claude Code, Codex, Cursor, Gemini…) has them
whether or not they are installed on that machine. This repo is the single source; a weekly
workflow in each consumer opens a PR when something here changes.

## Sets

| Set | Skills | For |
|---|---|---|
| `ponytail` | Ponytail's 6 skills + its always-on rules in `AGENTS.md` | every code repo |
| `review` | `repo-audit`, `code-review`, `architecture`, `tech-debt`, `testing-strategy`, `property-based-testing`, `mutation-testing`, `skill-scout` + the always-on English rule in `AGENTS.md` | every repo |
| `security` | `security-audit`, `differential-review`, `sharp-edges`, `entry-point-analyzer`, `variant-analysis`, `fp-check`, `supply-chain-risk-auditor`, `agentic-actions-auditor` | every code repo |
| `design` | `design-flow` (the one flow for designing UI: prototypes, critics, the human chooses), `impeccable` (+5 subagents), `no-ui-slop`, `uxkin-research`, `learn-taste`, `break-ui`, `accessibility-review`, `ux-copy` | repos with UI |
| `motion` | Emil Kowalski's motion skills (`emil-design-eng`, `animate`, `review-animations`, `choreograph`…) | repos with UI |
| `web` · `taste` | `web-design-guidelines`, `fix-layout-shift`, `pick-ui-library`, `prototype` · taste-skill (38 MB, marketing sites only) | web UIs |
| `apple` · `macos` · `swift` | Apple HIG (ehmo), UXKIN iOS flows/screens/review, `apple-design`, `mobile-native`, Liquid Glass, iOS accessibility, HealthKit, widgets and Live Activities · macOS HIG · `write-swift`, SwiftUI experts, Swift Testing, Swift Charts, keychain | days, fogar-agent |
| `rust` · `nextjs` · `python` · `homeassistant` | stack reviewers and experts (see `sets.json`) | per stack, see `consumers.json` |

`repo-audit` (one prioritised audit that orchestrates the others), `design-flow` (how every Fogar interface is designed) and `skill-scout` (find, audit and propose new skills; never installs) are ours. Every third-party skill is audited before entering a set: see `VETTING.md`. The rest are vendored
from upstream (see `sources.json` and each skill's `UPSTREAM` file).

## What a consumer repo gets

```
.fogar-skills.json                 {"sets": [...], "exclude": [], "adopt": []}
.claude/skills/<shared skills>     next to the repo's own skills, which are never touched
.claude/agents/<shared agents>
.claude/fogar-skills.lock.json     what is managed and from which commit
.agents/skills/<same skills>      real copies for OpenClaw, Codex and other Agent Skills hosts
AGENTS.md                          managed block: routing table + skill list for any AI
CLAUDE.md                          managed block importing AGENTS.md
.github/workflows/fogar-skills-sync.yml
```

A repo-local skill with the same name as a shared one wins; list it in `adopt` to replace it.

## Common tasks

- **Add a repo**: run `python3 scripts/install.py --target ../<repo>` once, commit, and add the repo
  to `consumers.json`. Requires *Settings → Actions → Allow GitHub Actions to create pull requests*.
- **Add or change a skill**: edit `skills/` and `sets.json`, run `python3 scripts/check.py`, PR.
  Never edit a vendored skill here; change upstream or turn it into a frozen copy in `sources.json`.
- **Upstream updates**: `update-upstream.yml` opens a PR monthly (`python3 scripts/vendor.py --update`).
- **Push changes to repos immediately**: add secret `FOGAR_SKILLS_DISPATCH_TOKEN` (fine-grained PAT,
  Contents read/write on the consumers). Without it, repos sync every Monday or on manual run.

Not included on purpose: Ponytail's band/board and Impeccable's plugin hooks (user-level plugin features; install the plugins on your machine for them), and marketing skills.

## Licences

Vendored skills keep their upstream licence (Apache-2.0 for Impeccable and Anthropic's skills,
MIT for `security-audit` by Cloudflare). See `NOTICE.md`. Our own files: Apache-2.0.
