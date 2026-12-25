# Working with Decision Diff

## When the user wants to configure another project

Start with [INSTALL.md](INSTALL.md). Keep this source checkout separate from the user's target. Use the requested project and operation only. A request to inspect, clone or review this repository alone does not authorize writing to another project.

## When reviewing a change

For a Decision Diff request, use [the review procedure](skills/decision-diff/SKILL.md). When the user only wants a review, leave files and external systems unchanged. For behavior changes in this project, apply the same checks at handoff.

## When maintaining this repository

- Keep documentation, prompts, help text, fixtures and examples in English.
- Keep the short policy in `templates/instructions.md` and the full review in `skills/decision-diff/SKILL.md`. Update the worked examples if you change the labels or intervention thresholds.
- Preserve existing user instructions, explicit project scope, repeatable installs, conflict detection and offline operation. Never run setup against a personal configuration or a real project to test the installer.
- Run `python3 -m unittest discover -s tests -v`. Exercise install, repeat install, check, update and uninstall in a disposable project. Check that the original files are restored.
- For a release, update `VERSION` and `CHANGELOG.md`. Test upgrades from an older receipt. Document any migration before changing the schema. Keep the MIT notice with distributed copies.
- Use fictional, minimal examples. Keep private prompts, repositories, tickets, logs and credentials out of the public tree.
