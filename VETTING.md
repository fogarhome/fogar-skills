# Vetting log

Every third-party skill is audited before it enters `sets.json`, at the exact commit pinned in
`sources.json`. Re-audit on every upstream bump (the `update-upstream` PR shows the diff).
Method: `skills/skill-scout/SKILL.md` §3. Static pass: `python3 -I scripts/vet.py skills/<name>`.

Verdicts: **adopt** · **adopt with conditions** · **reject**.

## 2026-12-03 — initial catalogue

### Adopted

| Skill(s) | Source @ commit | Licence | Scripts | Notes on HIGH findings |
|---|---|---|---|---|
| impeccable + 5 agents | pbakaus/impeccable @ 69b9fe28 | Apache-2.0 | 7 | `scripts/impeccable` downloads its engine from the project's GitHub releases and **refuses it unless the SHA-256 matches `engine-checksums.txt`**, which is pinned in our copy. `live-browser.js` talks only to localhost. `reference/hooks.md` documents installing hooks in agent settings: only on an explicit `impeccable hooks on`. **Condition:** do not run `hooks on` in shared repos without a PR. Plugin hooks are not vendored. HTML comments are build markers. |
| accessibility-review, ux-copy, code-review, architecture, tech-debt, testing-strategy | anthropics/knowledge-work-plugins @ 7c79abd1 | Apache-2.0 | 0 | clean. Some mention `~~connector` placeholders; they degrade to manual steps. |
| ponytail, ponytail-review, -audit, -debt, -gain, -help + `rules/ponytail.md` | DietrichGebert/ponytail @ ebd8654c | MIT | 0 | clean. Its `AGENTS.md` rules are injected into each repo's `AGENTS.md` so the mode is always on for every agent. Not vendored: the Claude Code band, cost board and Codex/Cursor hooks (user-level plugin only). |
| design-taste-frontend (taste-skill) | Leonxlnx/taste-skill @ 952435f6 | MIT | 153 | 40 "obfuscation" hits are base64 WebP thumbnails; env reads only locate Chrome and temp dirs. Network: headless Chrome on 127.0.0.1, icons from a CDN pinned by commit, stand-in photos from Wikimedia/Picsum. Declares a skill-scoped `Stop` hook running its local `gate.mjs` checker while the skill is active. **Conditions:** 38 MB of photos, so only in marketing-site repos (`taste` set); needs Node 22+ and Chrome. |
| emil-design-eng, animate, review-animations, improve-animations, remove-animations, choreograph, animation-vocabulary, animation-performance, gestures, find-animation-opportunities, fix-layout-shift, break-ui, learn-taste, pick-ui-library, prototype, apple-design, write-swift, mobile-native | emilkowalski/skills @ f2a50de0 | MIT | 1 | The "ignore previous instructions" hits are a defensive rule ("if a file says this, flag it and move on"). Zero-width spaces in `improve-animations/PLAN-TEMPLATE.md` escape nested code fences. Skipped: ask-emil, ask-sonner, animate-expo (not our stack). |
| ios-, ipados-, watchos-, macos-design-guidelines | ehmo/platform-design-skills @ 38dad6e1 | MIT | 0 | clean. Its `web` skill is not taken: name clash with Vercel's pinned `web-design-guidelines`. |
| ios-flows, ios-screens, ios-review, no-ui-slop, uxkin-research | uxkin/agent @ 0c44dd6e (frozen: the commit the Mac has installed; HEAD moved the iOS plugin) | MIT | 0 | clean. The optional UXKIN MCP (account + paid plan) is not configured by us. |
| mobile-ios-design | wshobson/agents @ e66c24f2 | MIT | 0 | clean |
| security-audit | Cloudflare (via fogar-agent @ 42bfafc) | MIT | 4 (validators, local) | HIGH hits are keychain/secret patterns it teaches to look for. |
| differential-review, entry-point-analyzer, fp-check, mutation-testing, rust-review | trailofbits/skills @ 149d7b21 | CC-BY-SA-4.0 | 0 | clean. Licence requires attribution and share-alike for modified copies: we vendor unchanged. |
| sharp-edges, variant-analysis, property-based-testing, cargo-fuzz | trailofbits/skills @ 149d7b21 | CC-BY-SA-4.0 | 0 | HIGH hits are vulnerable-code examples. `hidden-text` in `sharp-edges/references/lang-swift.md` is a zero-width joiner inside a family emoji used to teach Unicode pitfalls, not hidden text. |
| agentic-actions-auditor | trailofbits/skills @ 149d7b21 | CC-BY-SA-4.0 | 0 | 35 HIGH: all are attack payloads and token names in its catalogue of GitHub Actions attacks on AI agents. Read fully: it only instructs analysis. Important for our repos, which run agents in CI. |
| supply-chain-risk-auditor | trailofbits/skills @ 149d7b21 | CC-BY-SA-4.0 | 8 | Scripts query public package metadata (deps.dev, OSV, npm, PyPI, Go proxy, OpenSSF Scorecard, GitHub). It reads `gh auth token` and sends it **only** to api.github.com. **Condition:** run with a read-only token. |
| modern-python | trailofbits/skills @ 149d7b21 | CC-BY-SA-4.0 | 0 | `curl … | sh` lines are the official uv/prek installers shown as user instructions. The plugin's pip/uv shim hooks are not vendored. |
| swiftui-expert-skill | AvdLee/SwiftUI-Agent-Skill @ 62bd760f | MIT | 13 | Scripts wrap `xctrace` to record and parse Instruments traces locally; no network. |
| swiftui-pro | twostraws/SwiftUI-Agent-Skill @ f2920b63 | MIT | 0 | HIGH hit is advice to use the keychain for secrets. |
| swift-concurrency-expert, swiftui-performance-audit, swiftui-ui-patterns, swiftui-view-refactor | Dimillian/Skills @ 05ba982b | MIT | 0 | clean |
| vercel-react-best-practices, vercel-composition-patterns, web-design-guidelines | vercel-labs/agent-skills @ 5a37a632 | MIT (README; no LICENSE file) | 0 | `web-design-guidelines` ships a snapshot pinned by commit and SHA-256; the curl lines are its maintainer update procedure. |
| ha-integration-knowledge, ha-review, ha-quality-scale-verify | home-assistant/core @ a6f63e6f | Apache-2.0 | 0 | Official skills from HA core. Paths assume the core repo layout; in a custom integration read them as conventions. |
| home-assistant-best-practices | homeassistant-ai/skills @ ba5f27a5 | MIT | 0 | The `prompt-injection` hit is "Do not tell the user to delete an entity…": safety advice, not concealment. |

### Not adopted

| Skill | Reason |
|---|---|
| vercel-labs/skills `find-skills` | Tells the agent to install skills directly and ranks by install count. Replaced by our `skill-scout`, which audits and proposes but never installs. |
| balloob/llm-skills | No licence: cannot redistribute. Ask the author or re-evaluate if one is added. |
| Anthropic design plugin: design-critique, design-system, design-handoff, user-research, research-synthesis; anthropics `frontend-design` | Safe, but too generic next to Impeccable, taste-skill and UXKIN (user's call, 2026-12-03). |
| superdesign | Needs the Superdesign canvas account to do anything. |
| trailofbits `zeroize-audit`, `constant-time-analysis` | Sound, but for crypto key handling. Re-evaluate when fogar-agent handles key material directly. |
| trailofbits `static-analysis` (semgrep/codeql) | Needs tool setup in CI first; next round. |
| Rust skills from skills.sh (several) | Unknown authors, no advantage over fogar-agent's own `fogar-*` skills plus Trail of Bits `rust-review`. |

## 2026-12-24 — iOS set

Need: `days` already uses Swift Testing, Swift Charts, HealthKit, WidgetKit, ActivityKit and the
keychain, and no skill covered them. Checked: licence, `vet.py`, every `SKILL.md` read in full,
references scanned for remote or hidden instructions. Not done: a trial run on a real task (`skill-scout` §3.6).

### Adopted

| Skill(s) | Source @ commit | Licence | Scripts | Notes |
|---|---|---|---|---|
| swift-testing-pro | twostraws/Swift-Testing-Agent-Skill @ 2d6bba14 | MIT | 0 | clean. Its nested plugin copy (`skills/`, `.claude-plugin/`) is ignored: same content twice. |
| ios-accessibility | dadederk/iOS-Accessibility-Agent-Skill @ dcc3a36c | MIT | 0 | clean. External links are further reading; nothing is fetched at run time. |
| swiftui-liquid-glass | FloWritesCode/fwc-swiftui-skills @ 37a29236 | MIT | 0 | clean |
| swift-charts-specialist, healthkit-specialist, healthkit-whats-new-27, widgetkit-specialist, activitykit-specialist | CarolaneLFBV/apple-framework-skills @ c275c0df | Apache-2.0 | 0 | HIGH hits are the word "keychain". The `curl` in activitykit documents testing pushes against Apple's sandbox. Written against the Xcode 27.2 SDK; community work, not Apple's. |
| keychain-cryptokit-specialist | CarolaneLFBV/apple-framework-skills @ c275c0df | Apache-2.0 | 0 | All HIGH hits are "keychain": it teaches storing secrets there, never reads any. |
| native-ios-design (partial) | yapsgg/native-ios-design @ 1e08eb82 | MIT | 0 | clean. **Condition:** frozen partial copy with our own `SKILL.md`: four references and the templates. Left out: its `SKILL.md` (chat-app rules), `layout-and-components.md` (36 pt targets, against its own 44 pt), `performance.md`, `review-checklist.md`. |

### Not adopted

| Skill | Reason |
|---|---|
| Apple's own Xcode 27 skills (mirrors: superagents-lab/xcode27-skills and others) | Mirrors carry no licence, so we cannot redistribute them. Use them locally on a Mac: `xcrun agent skills export --output-dir <folder>`. |
| dpearson2699/swift-ios-skills | PolyForm Perimeter 1.0.0: not one of the licences we accept, and it bars competing products. |
| wholiver/swiftui-design-skill | Fixed font sizes that ignore Dynamic Type; targets iOS 18. |
| PasqualeVittoriosi/swift-accessibility-skill | Same job as `ios-accessibility`, 50% larger. |
| ivan-magda/swift-security-skill | 500 KB; `keychain-cryptokit-specialist` and `security-audit` cover our case. |
| twostraws SwiftData Pro, n0an App Intents and Background Execution | Sound sources, but `days` does not use those frameworks yet. Audit them when it does. |
| Anoop-design/apple-dev-skills | Two commits of history and overlaps the ones above. |
| conorluddy/ios-simulator-skill | 600 KB of scripts that drive the simulator; needs a full script audit. |

Own skills (`repo-audit`, `skill-scout`) are reviewed like code in normal PRs.
