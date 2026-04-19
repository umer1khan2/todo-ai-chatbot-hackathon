---
name: feedback_powershell_script
description: Known issue with create-new-feature.ps1 — errors on history/prompts directory creation but branch and spec dir ARE created
type: feedback
---

The PowerShell feature creation script at `.specify/scripts/powershell/create-new-feature.ps1` creates the git branch and `specs/<number>-<name>/` directory successfully, but errors with "positional parameter cannot be found that accepts argument 'prompts'" before it creates the `history/prompts/<number>-<name>/` directory.

**Why:** The script's $FeatureDescription parameter binding conflicts when the path "history/prompts" is encountered internally.

**How to apply:** After running the script, always manually create `history/prompts/<feature-name>/` with `mkdir -p`. Also manually create `specs/<feature-name>/checklists/` since the script does not create it. The branch and spec.md file ARE created correctly — no need to repeat those steps.

PowerShell executable path: `/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe`
