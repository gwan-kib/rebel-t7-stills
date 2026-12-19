"""Publish complete results without truncating or replacing existing files."""

import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile


@contextmanager
def output(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Output exists: {path}")
    with NamedTemporaryFile(dir=path.parent, suffix=path.suffix, delete=False) as f:
        temp = Path(f.name)
    try:
        yield temp
        with temp.open("rb") as f:
            os.fsync(f.fileno())
        os.link(temp, path)  # atomic no-clobber, even with two concurrent jobs
    finally:
        temp.unlink(missing_ok=True)
