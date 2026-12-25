# Set up Decision Diff

These instructions are for a coding agent or a person working in the **target project**. The **source** is a separate checkout of [RENCHILIU/decision-diff](https://github.com/RENCHILIU/decision-diff).

## Agent procedure

1. **Identify the operation and target.** Use the project open when the user requested setup. Record its absolute root before downloading anything. If multiple projects are plausible, ask which one. For a review alone, go directly to [the skill](skills/decision-diff/SKILL.md) and keep the project unchanged.
2. **Get the source outside the target.** Use a fresh temporary checkout or the user's trusted local copy. Prefer the requested tag or commit when supplied. Read this file, `install.py`, the [short instructions](templates/instructions.md) and the [review procedure](skills/decision-diff/SKILL.md). The installer requires Python 3.9+ with no third-party dependencies.
3. **Inspect existing guidance.** Read applicable instructions and check existing changes in the target. Identify the current tool using the mapping below. Preserve local choices, including stricter review rules. Respect organizational controls. Do not edit global settings, unrelated instruction files or CI configuration.
4. **Preview and apply.** Run the appropriate command below with `--dry-run` first. For authorized setup with a clean plan, run it again without that flag. Stop on a conflict. Do not force a rewrite, delete a receipt or replace a user's file wholesale to clear an error.
5. **Verify.** Run `check` after installation or update. Inspect the affected files, including new files. Confirm the original instructions remain outside a single managed section in each selected file. Check whether a higher-priority instruction file or ignore rule affects discovery. For removal, compare the project before and after instead.
6. **Hand off once.** Report target, version, instruction files, verification result and any warnings. Give one example review request. Leave changes uncommitted unless the user explicitly requested a commit. Do not send project data to the source repository.

## Choose the instruction file

Use the current client only unless the user requests several. When no client is specified or identifiable, use the default project guidance and tell the user which file was selected.

| Client | Option for install | Project instruction file |
| --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/customization/overview) | `--tool codex` | `AGENTS.md` |
| [Devin CLI](https://docs.devin.ai/cli/extensibility/skills/overview) | `--tool devin` | `AGENTS.md` |
| Other AGENTS.md readers | `--tool agents` (initial default) | `AGENTS.md` |
| [Claude Code](https://code.claude.com/docs/en/memory) | `--tool claude` | `CLAUDE.md` |
| [Gemini CLI](https://geminicli.com/docs/cli/gemini-md/) | `--tool gemini` | `GEMINI.md` |
| [GitHub Copilot](https://docs.github.com/en/copilot/reference/custom-instructions-support) | `--tool copilot` | `.github/copilot-instructions.md` |

Every option shares one copy of the review at `.agents/skills/decision-diff/SKILL.md`. A client that reads project instructions can open that file as Markdown. Native skill discovery, instruction precedence and reload behavior vary by client. If a client has already loaded its instructions, start a fresh task or ask it to read the new section explicitly.

For clients using custom paths or an active `AGENTS.override.md`, check which instructions are in effect. The installer leaves override files untouched. If there is a conflict, explain it and recommend the smallest compatible change.

## First installation

In these POSIX shell examples, keep `project` and `source_dir` set to absolute paths in the same shell. On Windows, use the equivalent paths with `py -3 -I`.

```sh
# Run from the target project's root, before changing directories.
project="$PWD"
source_dir="$(mktemp -d)"
git clone --depth 1 https://github.com/RENCHILIU/decision-diff.git "$source_dir"
git -C "$source_dir" rev-parse HEAD

# Example for Codex. Replace the tool option as needed.
python3 -I "$source_dir/install.py" install --target "$project" --tool codex --dry-run
python3 -I "$source_dir/install.py" install --target "$project" --tool codex
python3 -I "$source_dir/install.py" check --target "$project"
```

For example, `--tool codex --tool claude` selects both files. Repeating `install` with a new tool adds it while retaining previously managed files. Repeating it without a tool keeps the recorded selection. An installation from a newer source also refreshes managed content.

### What gets written

- A bounded section in each selected instruction file. Existing UTF-8 content is preserved. Use the space **outside** the markers for local preferences.
- `.agents/skills/decision-diff/SKILL.md` and its MIT `LICENSE`.
- `.agents/skills/decision-diff/installation.json` with the package version, relative target names, content checksums and formatting metadata. Keep this file with the installation for future changes. It stores no original project text.

No global configuration, hooks, PR templates or CI jobs are installed. The optional [PR snippet](templates/pull-request.md) can be copied into a team's existing format. If sharing through version control, include all managed files and check whether the project ignores any of them.

## Update, check or remove

Use a fresh source checkout for updates. Run only the requested operation. Each command uses the tool selection from the receipt.

**Update**

```sh
python3 -I "$source_dir/install.py" update --target "$project" --dry-run
python3 -I "$source_dir/install.py" update --target "$project"
python3 -I "$source_dir/install.py" check --target "$project"
```

**Verify without writing**

```sh
python3 -I "$source_dir/install.py" check --target "$project"
```

A zero exit status means the managed files match the source checkout. A nonzero status can indicate a missing installation, local edits, a different version or another error. Read the diagnostic. A file check cannot prove that a client loaded the rules.

**Remove all recorded integrations**

```sh
python3 -I "$source_dir/install.py" uninstall --target "$project" --dry-run
python3 -I "$source_dir/install.py" uninstall --target "$project"
```

Removal keeps text outside the markers and unrelated files. It removes an instruction file only when setup created it and no outside text remains. Empty directories may remain. The installer checks managed content before writing and attempts to roll back completed file changes on a write failure. Keep normal project backups.

## Resolve a conflict

- **Edited block or skill** — Compare against the version in the receipt. Save custom rules outside the managed section. Restore only the original managed content from a trusted copy of that version, then rerun the preview.
- **Missing receipt, unknown markers or existing skill** — Inspect the current files and history. Restore a matching receipt from version control when available. Treat unexplained files as user-owned. Do not impersonate an installation by inventing a receipt.
- **Symbolic link** — The installer refuses linked target files and directories. Review the destination with the owner and use manual setup if appropriate.
- **Network access is limited** — Use an approved local copy or an extracted source archive. The installer itself runs offline.

## Without the installer

For a single read-only review, give your assistant the [skill text](skills/decision-diff/SKILL.md), the change and the original request. No installation is needed.

For manual setup, append the [short instructions](templates/instructions.md) to the selected project guidance, and copy the [review file](skills/decision-diff/SKILL.md) and [license](LICENSE) to `.agents/skills/decision-diff/` without replacing existing files. Record the revision in your own notes. Manual installations require manual updates and removal. The installer intentionally refuses to take ownership of existing files.
