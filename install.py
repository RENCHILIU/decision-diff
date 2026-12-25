"""Install Decision Diff in one project. Uses only the Python standard library."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile


SOURCE = Path(__file__).resolve().parent
DIRECTORY = ".agents/skills/decision-diff"
RECEIPT = f"{DIRECTORY}/installation.json"
PAYLOAD = {
    f"{DIRECTORY}/SKILL.md": "skills/decision-diff/SKILL.md",
    f"{DIRECTORY}/LICENSE": "LICENSE",
}
RELEASE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
HOSTS = {
    "agents": "AGENTS.md",
    "codex": "AGENTS.md",
    "devin": "AGENTS.md",
    "claude": "CLAUDE.md",
    "gemini": "GEMINI.md",
    "copilot": ".github/copilot-instructions.md",
}
BEGIN = "<!-- decision-diff:begin -->"
END = "<!-- decision-diff:end -->"


class Conflict(Exception):
    """A local file or installation state needs attention."""


def digest(text):
    # Git may convert line endings between checkout and commit.
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def location(root, name):
    """Use only fixed paths from the allowlist, even with an edited receipt."""
    current = root
    for part in Path(name).parts:
        current = current / part
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            raise Conflict(f"Refusing to follow a link at {current}")
    if current.exists() and not current.is_file():
        raise Conflict(f"Expected a regular file at {current}")
    return current


def read(root, name):
    path = location(root, name)
    if not path.exists():
        return None
    data = path.read_bytes()
    if b"\x00" in data:
        raise Conflict(f"Expected UTF-8 text in {name}")
    return data.decode("utf-8")


def parse_receipt(text):
    data = json.loads(text)
    if not isinstance(data, dict) or data.get("schema") != 1:
        raise Conflict("Unknown receipt format. Check the installer version.")
    hosts = data.get("hosts")
    files = data.get("files")
    if (not isinstance(hosts, dict) or not hosts or not set(hosts) <= set(HOSTS.values())
            or not isinstance(files, dict) or set(files) != set(PAYLOAD)
            or not isinstance(data.get("version"), str)
            or not RELEASE.fullmatch(data["version"])
            or not isinstance(data.get("block"), str)):
        raise Conflict(f"Invalid paths or metadata in {RECEIPT}")
    for info in hosts.values():
        if (not isinstance(info, dict) or type(info.get("created")) is not bool
                or type(info.get("separator")) is not int or info["separator"] not in (0, 1, 2)):
            raise Conflict(f"Invalid instruction metadata in {RECEIPT}")
    return data


def split_host(name, text, expected):
    if text is None or text.count(BEGIN) != 1 or text.count(END) != 1:
        raise Conflict(f"Missing or duplicate markers in {name}")
    start = text.index(BEGIN)
    stop = text.index(END) + len(END)
    if stop <= start or digest(text[start:stop]) != expected:
        raise Conflict(f"Managed block changed in {name}. Move custom rules outside it first.")
    return text[:start], text[stop:]


def plan(root, action, tools):
    """Validate the entire installation before creating directories or writing."""
    previous = read(root, RECEIPT)
    if previous is None and action != "install":
        raise Conflict(f"No installation receipt at {RECEIPT}")
    old = parse_receipt(previous) if previous is not None else None
    version = (SOURCE / "VERSION").read_text(encoding="utf-8").strip()
    if not RELEASE.fullmatch(version):
        raise Conflict("Invalid VERSION in the installer checkout")
    if old and action != "uninstall":
        source_version = tuple(map(int, version.split(".")))
        previous_version = tuple(map(int, old["version"].split(".")))
        if previous_version > source_version:
            raise Conflict("This installer is older than the installed version.")
    remove = action == "uninstall"
    body = (SOURCE / "templates/instructions.md").read_text(encoding="utf-8").strip()
    block = f"{BEGIN}\n{body}\n{END}"
    state = {"schema": 1, "version": version, "block": digest(block), "hosts": {}, "files": {}}
    changes = {}

    def stage(name, before, after):
        if before != after:
            changes[name] = (before, after)

    for name, source in PAYLOAD.items():
        before = read(root, name)
        if old:
            if before is None or digest(before) != old["files"][name]:
                raise Conflict(f"Missing or edited managed file {name}. Reconcile it first.")
        elif before is not None:
            raise Conflict(f"Refusing to overwrite unowned file {name}")
        content = (SOURCE / source).read_text(encoding="utf-8")
        state["files"][name] = digest(content)
        if before is not None and digest(before) == digest(content):
            content = before
        stage(name, before, None if remove else content)

    known = old["hosts"] if old else {}
    hosts = set(known)
    if action == "install":
        hosts.update(HOSTS[t] for t in (tools or ([] if known else ["agents"])))
    for name in sorted(hosts):
        before = read(root, name)
        text = before or ""
        eol = "\r\n" if "\r\n" in text else "\n"
        if name in known:
            prefix, suffix = split_host(name, before, old["block"])
            info = known[name]
        else:
            if BEGIN in text or END in text:
                raise Conflict(f"Untracked Decision Diff markers in {name}")
            separator = 0 if not text or text.endswith(eol * 2) else (1 if text.endswith(eol) else 2)
            info = {"created": before is None, "separator": separator}
            prefix, suffix = text + eol * separator, eol
        state["hosts"][name] = info
        if remove:
            # Preserve all edits outside the block, including any appended rules.
            for _ in range(info["separator"]):
                if prefix.endswith(eol):
                    prefix = prefix[:-len(eol)]
            if suffix.startswith(eol):
                suffix = suffix[len(eol):]
            if prefix and suffix and not prefix.endswith("\n") and not suffix.startswith(("\r", "\n")):
                prefix += eol
            after = prefix + suffix
            if info["created"] and not after:
                after = None
        else:
            after = prefix + block.replace("\n", eol) + suffix
        stage(name, before, after)

    receipt = json.dumps(state, indent=2, sort_keys=True) + "\n"
    if previous and previous.replace("\r\n", "\n") == receipt:
        receipt = previous
    stage(RECEIPT, previous, None if remove else receipt)
    return changes, state


def replace(root, name, before, after):
    path = location(root, name)
    if read(root, name) != before:
        raise Conflict(f"{name} changed during setup. Retry after reviewing it.")
    if after is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".decision-diff-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(after.encode("utf-8"))
        if before is not None:
            os.chmod(tmp, stat.S_IMODE(path.stat().st_mode))
        if read(root, name) != before:
            raise Conflict(f"{name} changed during setup. Review it before retrying.")
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def apply(root, changes):
    completed = []
    try:
        for name, (before, after) in changes.items():
            replace(root, name, before, after)
            completed.append(name)
    except (OSError, ValueError, Conflict, KeyboardInterrupt):
        for name in reversed(completed):
            before, after = changes[name]
            try:
                replace(root, name, after, before)
            except (OSError, ValueError, Conflict) as error:
                print(f"Rollback needs attention for {name}: {error}", file=sys.stderr)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "update", "check", "uninstall"])
    parser.add_argument("--target", required=True, type=Path, help="existing project directory")
    parser.add_argument("--tool", action="append", choices=sorted(HOSTS),
                        help="instruction file for install, repeat for more tools (default: agents)")
    parser.add_argument("--dry-run", action="store_true", help="show changes without writing")
    args = parser.parse_args()
    if args.tool and args.action != "install":
        parser.error("--tool is only for install. Other actions use the recorded targets.")
    requested = args.target.expanduser()
    if requested.is_symlink():
        raise Conflict("Use the actual project path instead of a symlink.")
    root = requested.resolve()
    if (not root.is_dir() or root in (SOURCE, Path(root.anchor), Path.home().resolve())
            or SOURCE in root.parents):
        raise Conflict("Choose an existing project outside the Decision Diff checkout.")
    changes, state = plan(root, args.action, args.tool)
    print(f"Decision Diff {state['version']} | {args.action} | {root}")
    print("Instructions:", ", ".join(state["hosts"]))
    if "AGENTS.md" in state["hosts"] and (root / "AGENTS.override.md").exists():
        print("Warning: AGENTS.override.md may take precedence. Review the active instructions.")
    for name, (before, after) in changes.items():
        verb = "create" if before is None else "remove" if after is None else "modify"
        print(f"  {verb} {name}")
    if args.action == "check":
        if changes:
            print("Update available. Use the update command.")
            return 1
        print("OK. Managed files and rules match this checkout.")
    elif args.dry_run:
        print("Preview only. No files changed.")
    elif changes:
        apply(root, changes)
        print("Done. Inspect the project diff.")
    else:
        print("Already up to date.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Conflict, OSError, ValueError) as problem:
        sys.exit(f"Decision Diff: {problem}")
