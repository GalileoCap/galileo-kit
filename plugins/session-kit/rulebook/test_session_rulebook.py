"""Cases for session_rulebook.py. Run it: python3 rulebook/test_session_rulebook.py

Each case builds a small project and a Claude directory in temporary
directories, runs the command over them and reads its exit code and lines.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL = str(Path(__file__).with_name("session_rulebook.py"))


def tree(files: dict[str, str]) -> str:
    root = tempfile.mkdtemp(prefix="session-rulebook-")
    for name, text in files.items():
        path = Path(root, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def run(root: str, claude_dir: str, measure_dir: str | None = None) -> tuple[int, str]:
    out = subprocess.run(
        [sys.executable, TOOL, "--root", root, "--claude-dir", claude_dir, "--measure-dir", measure_dir or tree({})],
        capture_output=True, text=True, timeout=30,
    )
    return out.returncode, out.stdout + out.stderr


failures: list[str] = []


def case(name: str, ok: bool, detail: str = "") -> None:
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        failures.append(name + ("\n" + detail if detail else ""))


def five(n: int) -> str:
    return " ".join(["word"] * n) + "\n"


# The rules group: the user's file with its import, the project's file, its rules directory. An import line is a word the model reads.
# The handoff is a group of its own, under its ceiling.
claude_dir = tree({"CLAUDE.md": "@global/rules.md\n" + five(10), "global/rules.md": five(100)})
root = tree({
    "CLAUDE.md": five(20) + "@docs/more.md\n",
    "docs/more.md": five(5),
    ".claude/rules/one.md": five(3),
    "CLAUDE.local.md": five(7),
    ".claude/skills/a/SKILL.md": five(30),
    "plugins/x/skills/b/SKILL.md": five(40),
})
code, out = run(root, claude_dir)
case("every file a turn loads is counted, imports included, and the totals are under the default budgets",
     code == 0 and "rules: 140 of 7,500 words" in out and "handoff: 7 of 800 words" in out and "skills: 30 of 16,000 words" in out, out)
case("each file is listed with its count", "    100  ~/" in out or "    100  " in out and "global/rules.md" in out and "      5  docs/more.md" in out, out)

# The budgets and the extra skill files come from the project's settings.
Path(root, ".claude/claude-kit.json").write_text(
    '{"rulebook": {"rules": 100, "skills": 60, "skills_from": ["plugins/*/skills/*/SKILL.md"]}}\n', encoding="utf-8")
code, out = run(root, claude_dir)
case("a group over its budget fails, naming the total and the budget",
     code == 1 and "rules: 140 words over its budget of 100" in out and "skills: 70 words over its budget of 60" in out, out)
case("skills_from adds a plugin's skills to the skills group", "plugins/x/skills/b/SKILL.md" in out, out)

# The handoff fails on its own ceiling, and never takes the rules over theirs.
Path(root, ".claude/claude-kit.json").write_text('{"rulebook": {"rules": 140, "local": 5}}\n', encoding="utf-8")
code, out = run(root, claude_dir)
case("a handoff over its ceiling fails alone, the rules at their budget pass",
     code == 1 and "handoff: 7 words over its budget of 5" in out and "rules: 140 of 140 words" in out, out)

# A file that is missing is skipped, and an import loop is read once.
root = tree({"CLAUDE.md": "@CLAUDE.md\n@gone.md\n" + five(4)})
code, out = run(root, tree({}))
case("a missing file or import is skipped and a loop is read once", code == 0 and "rules: 6 of 7,500 words" in out, out)

# The engine's own count, from the timeline the session-kit module writes: the newest memory line that
# lists one of this project's files is read, an older one and another project's are not.
root = tree({"CLAUDE.md": five(20), "CLAUDE.local.md": five(7)})
here = Path(root).resolve()


def memory(files: list[tuple[Path, str, int]]) -> str:
    return '{"at": 1, "ev": "turn.end"}\n' + json.dumps({"at": 2, "ev": "memory", "files": [{"path": str(p), "type": t, "tokens": n} for p, t, n in files]}) + "\n"


measured = tree({
    "sess-old/1700000000000.jsonl": memory([(here / "CLAUDE.md", "Project", 999)]),
    "sess-new/1700000005000.jsonl": memory([(here / "CLAUDE.md", "Project", 31), (here / "CLAUDE.local.md", "Local", 12), (Path("/elsewhere/MEMORY.md"), "AutoMem", 40)]),
    "sess-other/1700000009000.jsonl": memory([(Path("/another/CLAUDE.md"), "Project", 5)]),
})
code, out = run(root, tree({}), measured)
case("each file the engine measured shows its tokens beside its words, from the newest line of this project",
     code == 0 and "     20  CLAUDE.md  (31 tokens)" in out and "      7  CLAUDE.local.md  (12 tokens)" in out and "999" not in out, out)
case("a memory file the engine loads and the rulebook does not count is listed apart, with the total",
     "/elsewhere/MEMORY.md" in out and "AutoMem" in out and "83 tokens" in out and "sess-new" in out, out)
code, out = run(root, tree({}))
case("with no timeline the words stand alone", code == 0 and "tokens" not in out, out)

if failures:
    print(f"\n{len(failures)} failed")
    for f in failures:
        print(f)
    sys.exit(1)
print("\nall passed")
