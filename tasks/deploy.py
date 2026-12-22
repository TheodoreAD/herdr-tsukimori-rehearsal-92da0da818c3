"""Copying this repository's own files into a Herdr app home.

Two ways, because a layout is something a person rearranges in the app and a mod is not. A seeded file
(`Mechanism.CONFIG_FILE`) is written only when it is absent, so an edit made in the app is the person's
to keep. A managed file (`Mechanism.MANAGED_FILE`) is this repository's to own: a changed source is
copied over the old one. Nothing here asks, records or diffs; the machine-wide installer that does is
`power-user-linux-setup`'s, and takes the mods from a tagged release of this repository.
"""

import shutil
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

_REPO_ROOT = Path(__file__).parent.parent


class Mechanism(Enum):
    CONFIG_FILE = "config-file"
    MANAGED_FILE = "managed-file"


@dataclass(frozen=True)
class Managed:
    path: Path  # where the app reads it
    source: str  # the file in this repository, relative to its root
    mechanism: Mechanism

    @property
    def src(self) -> Path:
        return _REPO_ROOT / self.source


def deploy(managed: Managed) -> bool:
    """Copy one file; returns whether the destination changed."""
    if managed.mechanism is Mechanism.CONFIG_FILE and managed.path.exists():
        return False
    if managed.path.exists() and managed.path.read_bytes() == managed.src.read_bytes():
        return False
    managed.path.parent.mkdir(parents=True, exist_ok=True)
    _ = shutil.copyfile(managed.src, managed.path)
    return True
