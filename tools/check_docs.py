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
            if (
                "run\n" in commands
                and "cancel" not in commands
                and "quit" not in commands
            ):
                assert "Stopped: OK" in job.stdout, page
            for op in ("live", "review"):
                if op in commands.splitlines():
                    assert (
                        (Path(d) / (op + ".ppm"))
                        .read_bytes()
                        .startswith(b"P6\n320 200\n255\n")
                    )
            sessions += 1
print(f"{len(pages)} pages, {links} local links, {sessions} working lab examples")
