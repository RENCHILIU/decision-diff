# Decision Diff

**See the product decisions your coding agent made on your behalf.**

You ask for a CSV export for one report. The agent ships it. All tests pass. Tomorrow, everyone on the account gets CSV instead of PDF.

A Decision Diff makes that choice visible before you find it in production.

> ### Decision Diff
>
> **Mismatch** · The export handler saves the format on the account. Future reports for every teammate switch from PDF to CSV. Keep the override on this request.
>
> **Unverified** · The test checks that the job was accepted. Opening the downloaded file is still untested.

[Set up a project](INSTALL.md) · [See example reviews](examples/reviews.md) · [Read the skill](skills/decision-diff/SKILL.md) · [MIT license](LICENSE)

## Give this to your coding agent

Open the project you want to configure and paste this prompt.

```text
Set up Decision Diff from https://github.com/RENCHILIU/decision-diff
for this project and the coding tool you are using. Follow INSTALL.md.
Preserve existing instructions, verify the installation and show the changed
paths. Leave the changes uncommitted.
```

The agent needs access to the source, a writable project and Python 3.9+ for automated setup. It can use a separate checkout or an extracted source archive. Cloning alone changes nothing in your project. [Manual and read-only options](INSTALL.md#without-the-installer) are available.

## What changes in daily use

Keep asking for features as usual. The project guidance asks the agent to check **two independent questions** at handoff.

1. **What changed for users?** Compare the previous behavior with the implementation, including defaults, side effects and people outside the requested scope.
2. **What did the request promise?** Walk through the user's final step. Missing work can be invisible in the code diff.

| Situation | Expected behavior |
| --- | --- |
| Routine implementation choice | Proceed quietly. |
| Reversible, material product assumption | Proceed within scope. Summarize its impact once. |
| Clear conflict with the request | Fix it within an implementation task. Flag it in read-only review. |
| Unresolved choice involving data loss, access, cost, compatibility or a core outcome | Ask one focused question before taking that step. Keep working on independent tasks. |
| Missing evidence | Say what was verified and where the evidence stops. |

The handoff aims for less than a minute of reading. Routine work can have no Decision Diff at all. This is guidance for an agent. It does not enforce a merge policy, change tool permissions or guarantee that the agent catches every issue.

## Try a read-only review

```text
Use Decision Diff to review this change against the original request.
Check one boundary case and the user's final step. Cite evidence for each
material finding. Return the review here without editing or posting anything.
```

Supply the ticket or acceptance criteria when they are outside the current conversation. The reviewer should mark an unknown baseline explicitly. For team handoffs, copy the optional [PR section](templates/pull-request.md) into your existing template.

## Install from a terminal

From the root of the project you want to configure, use a separate checkout. These commands use a POSIX shell.

```sh
project="$PWD"
source_dir="$(mktemp -d)"
git clone --depth 1 https://github.com/RENCHILIU/decision-diff.git "$source_dir"
python3 -I "$source_dir/install.py" install --target "$project" --dry-run
python3 -I "$source_dir/install.py" install --target "$project"
python3 -I "$source_dir/install.py" check --target "$project"
```

The default adds a small managed section to `AGENTS.md` and installs the shared review under `.agents/skills/decision-diff/`. To select a different file, add `--tool claude`, `--tool gemini` or `--tool copilot` to the **install** commands. Repeat the flag to configure several clients. See the [tool mapping](INSTALL.md#choose-the-instruction-file).

The installer uses the Python standard library. It makes no network requests, installs no hooks and never commits files. Review the script and use a trusted revision. The installed review works without the source checkout.

## Update or remove

Use a fresh checkout and follow the [maintenance instructions](INSTALL.md#update-check-or-remove). Or ask your agent to do either operation.

```text
Update this project's Decision Diff from https://github.com/RENCHILIU/decision-diff
following INSTALL.md. Keep the current integrations. Show changes and run check.
```

```text
Uninstall Decision Diff from this project following the repository's INSTALL.md.
Keep all of my own instructions and leave the changes uncommitted.
```

Updates are explicit. Keep custom rules outside the managed block. Conflicting edits stop an update or removal before writing.

## Contribute

Run `python3 -m unittest discover -s tests -v` from this checkout. If you change the workflow, exercise the [review scenarios](examples/reviews.md) as well. A useful improvement catches a real surprise or removes a needless interruption. Use fictional examples in public reports.

[Changelog](CHANGELOG.md) · [MIT](LICENSE)
