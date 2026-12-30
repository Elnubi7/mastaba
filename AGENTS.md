# Working rules

- Follow [the generated app architecture](docs/ARCHITECTURE.md) when changing templates.
- Keep the CLI and generated projects cross-platform: Windows, Linux (including WSL), and macOS.
- Use `pathlib` and explicit UTF-8 for filesystem text. Do not add Bash-only scripts, Makefiles, or symlinks.
- Keep changes within this repository. Never commit secrets or push to a remote.
- Work one phase at a time. Verify the phase, summarize its changes, and stop for review.
- Keep the generated app focused; defer scalability work until it is needed.
