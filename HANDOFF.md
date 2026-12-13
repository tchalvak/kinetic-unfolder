# Development handoff — December 12, 2026 (Eastern)

## Resume here

[Original ChatGPT development conversation](https://chatgpt.com/c/6b1dc3e8-bf24-83ea-aaf8-a0d86f0c2ad0) (requires access to the original chat; repository documentation is sufficient to resume without it).

Suggested restart prompt: Read AGENTS.md, HANDOFF.md and the latest entries in prompt_log.txt in tchalvak/kinetic-unfolder. Check current main and open PRs, summarize what has changed since this checkpoint, then help me choose the next refinement. Do not merge or edit until I approve the next step.

## Git checkpoint

- PR #5 merged into main at 488eafb74090d657ab272dc5c8bb2114b13429ce506efbb602ad4c9fb7631bde.
- [PR #6](https://github.com/tchalvak/kinetic-unfolder/pull/6): feature/blank-section-slides-ag6 → main; configurable additional header-only slides, default Postlude.
- [PR #7](https://github.com/tchalvak/kinetic-unfolder/pull/7): feature/blank-slide-ui-ag6 → PR #6 branch; per-service blank-slide selection. Head 50d13ec922ad5392d9b6021285be301091a6013297055f41e548a828707432c0.
- PRs #6–#8 have merged. Main checkpoint: 8a8cbb118994297683ba6be9bf16ecac3f8581f9a358a6171b3011444c784cbc.
- Branch ci/regression-tests-ag6 adds GitHub Actions regression testing. Check the PR and Actions status for actual results.

## Code map

| Path | Responsibility |
|---|---|
| bulletin_app/app.py | Streamlit uploads, preview, settings and download |
| bulletin_app/engine.py | Parse, consolidate and generate slides |
| bulletin_app/capabilities.py | Reusable matching, pagination, legacy conversion and hymn binding |
| bulletin_app/rules.json | Section recognition and consolidation |
| bulletin_app/input_settings.json | Word limits (Call to Worship 36, hymns 100), max hymns 7 |
| bulletin_app/output_settings.json | Minimum font sizes, announcement limit, blank slide defaults |
| bulletin_app/test_engine.py | Regression tests |
| prompt_log.txt | Chronological user requests |

## Current behavior and decisions

Hymn headers are case-insensitive and accept leading stars; verse markers are optional, and subsequent uppercase headings can terminate hymns. Postlude consumes remaining bulletin text and bypasses pagination. Non-hymn output headers lose asterisks. Uploaded hymn lyrics have no generated repeated heading. Category badges distinguish metadata from bulletin text. Blank slides are additional header-only slides, not replacements for original content. Scripture defaults to CEB and supports a configurable provider; verify actual fallback behavior before changing it.

## First steps next session

1. Review and merge the stacked PRs if acceptable; verify branch status and fetch main.
2. Follow README setup and run the full regression suite. Recent agent changes were not executed locally; no passing result is claimed.
3. Smoke-test using the known fixtures (verify files exist): data/2026 12 13 Advent 3(1).doc, data/2026 12 13 Announcements.pptx, and compare against data/2026 12 13 Service Joy.pptx.
4. Inspect generated slides for overflow, especially 100-word hymns and unpaginated Postlude. Check blank slide ordering and starred headers.
5. Suggested next refinement: verify the new GitHub Actions regression workflow, then consider a slide overflow diagnostic. Uppercase song titles can still be mistaken for headings; embedded source hymn titles may still appear in lyrics.

## Handoff maintenance

Replace this snapshot with current facts at the next checkpoint. Keep prompt_log.txt append-only; record actual validation and unresolved decisions here rather than relying on chat history.
