"""Check local links, guide coverage, and lab transcripts. Never execute Markdown as shell."""

import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs"
pages = [ROOT / "README.md", *sorted(DOC.rglob("*.md"))]
features = set((DOC / "features").glob("*.md"))
assert len(features) == 22
links = 0
sessions = 0
labels = {
    "bash": "Bash",
    "powershell": "PowerShell",
    "lab": "T7 lab",
    "json": "JSON file",
}
counts = dict.fromkeys(labels, 0)
for page in pages:
    content = page.read_text()
    assert content.startswith("# ") and content.count("```") % 2 == 0, page
    targets = set()
    for url in re.findall(r"\]\(([^)]+)\)", content):
        if url.startswith("https://"):
            continue
        target = (page.parent / url.split("#")[0]).resolve()
        assert target.is_relative_to(ROOT) and target.exists(), (page, url)
        targets.add(target)
        links += 1
    if page.name == "README.md":
        assert features.issubset(targets), features - targets
        assert DOC / "windows.md" in targets, page
    if page in features:
        for title in [
            "Controls and defaults",
            "Try it",
            "How it works",
            "Evidence and limitations",
            "Turn it off",
            "Source",
        ]:
            assert title in content, (page, title)
    # Each example needs its own location cue. Syntax checking must never
    # run package installation, WSL setup or a private emulator command.
    last = 0
    for block in re.finditer(r"^```(\w*)\n(.*?)^```$", content, re.M | re.S):
        language, code = block.groups()
        assert language in labels, (page, language)
        cue = "**" + labels[language] + " · "
        assert cue in content[last : block.start()], (page, cue, code[:50])
        last = block.end()
        counts[language] += 1
        if language == "bash":
            subprocess.run(
                ["bash", "--noprofile", "--norc", "-n"],
                input=code,
                text=True,
                check=True,
                timeout=5,
                env={},
            )
        elif language == "lab":
            assert code.splitlines()[-1] == "quit", page
    for example in re.findall(r"```json\n(.*?)```", content, re.S):
        json.loads(example)
    for commands in re.findall(r"```lab\n(.*?)```", content, re.S):
        with tempfile.TemporaryDirectory() as d:
            job = subprocess.run(
                [ROOT / "build/stilllab"],
                cwd=d,
                input=commands,
                text=True,
                capture_output=True,
                timeout=5,
            )
            assert job.returncode == 0, (page, job.stderr, job.stdout)
            if page.name == "modules.md":
                assert "Interrupted and restored" in job.stdout, page
            elif "cancel" in commands.splitlines():
                assert "Cancelled" in job.stdout, page
            elif "run" in commands.splitlines():
                assert "Stopped: OK" in job.stdout, page
            for op in ("live", "review"):
                if op in commands.splitlines():
                    assert (
                        (Path(d) / (op + ".ppm"))
                        .read_bytes()
                        .startswith(b"P6\n320 200\n255\n")
                    )
            sessions += 1
assert all(counts.values()) and counts["lab"] == sessions
print(f"{len(pages)} pages, {links} local links, {sessions} working lab examples")
print(f"Labelled blocks {counts}. Bash syntax checked. PowerShell labels only.")
