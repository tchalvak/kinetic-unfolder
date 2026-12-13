# Development instructions

Kinetic Unfolder converts church bulletins and optional supplementary presentations into worship slides using Python and Streamlit.

- Read README.md and HANDOFF.md before making changes. Check current GitHub PR and branch state; the handoff is a dated snapshot, not live status.
- Fetch latest remote changes before editing. Branch from main for independent work or the relevant feature branch for stacked work. Never force push or merge without maintainer authorization.
- Append the latest user prompt to prompt_log.txt on every commit. Commits made by the Ag6 assistant end with --Ag6.
- Keep recognition rules, word limits and output settings configurable. Preserve existing behavior unless explicitly changing it.
- Blank means no body content, not necessarily headerless. Preserve asterisks in hymn headers only; uploaded hymn lyric slides do not get repeated generated titles.
- Add regression tests for behavior changes. Run python -m pytest bulletin_app when possible; report actual results or blockers, never imply unrun tests passed.
- Update HANDOFF.md at session checkpoints with current branches, PRs, validation status and next steps. Do not commit credentials or provider tokens.
