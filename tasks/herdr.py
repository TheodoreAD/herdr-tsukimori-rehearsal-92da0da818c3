"""The tasks this repository's own work on Herdr needs: the layout and its mods, the shared modules each
mod holds a copy of, the font the agent states are drawn with, the text outline and the picture of the
session panel, and the type files taken from the installed app.

Nothing here installs software on a machine. Putting the layout and the mods into an app home is
`reload_mod` while working and, on a machine, `power-user-linux-setup`'s `inv herdr.install-mods`, which
takes the mods from a tagged release of this repository and the upstream mods it also installs from
reviewed commits. `docs/herdr.md` is the page for a person.
"""

import json
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from invoke import Context, task
from invoke.exceptions import Exit

from . import creature_font, deploy, herdr_preview, herdr_shared

_REPO_ROOT = Path(__file__).parent.parent
APP_HOME = Path.home() / ".config" / "herdr-app"
MODS_DIR = APP_HOME / "mods"

# Added to an upstream mod that lacks them, by the machine installer, which reads these files from a tagged
# release of this repository.
_ADDED_PATCHES = (
    # Agent states as forest spirits: the patch swaps the mod's marks for `shared/creature.js`.
    ("better-changes", "config/herdr-app/patches/better-changes-creatures.patch"),
)
# Where `shared/creature.js` is copied to as `views/creature.js` on deploy: a mod that is patched to
# import it, and this repo's own sidebar, which imports it as written.
_CREATURE_JS = "config/herdr-app/shared/creature.js"
_CREATURE_MODS = ("better-changes", "tsukimori-sidebar")
# The spirits' pixel maps, and the font `render-creatures` builds from them for the mods.
_CREATURE_MAPS = "config/herdr-app/creatures.txt"
# Herdr loads a font file once: a changed font shows after it restarts.
_CREATURE_FONT = "config/herdr-app/mods/tsukimori-forest/fonts/tsukimori-spirits.ttf"

_OWN_MODS_DIR = _REPO_ROOT / "config" / "herdr-app" / "mods"
# This repo's own colour themes; Settings → Look lists whatever is in Herdr's `themes/`.
_THEMES = "config/herdr-app/themes"
_TYPES = _REPO_ROOT / "config" / "herdr-app" / "types"
# Herdr writes both on every start, so the installed copies are the running app's own.
_APP_TYPE_FILES = ("gpui-kit.d.ts", "herdr.d.ts")


def own_mod_names() -> list[str]:
    """This repo's own mods (`config/herdr-app/mods/<name>/`), reviewed here rather than pinned."""
    return sorted(p.name for p in _OWN_MODS_DIR.iterdir() if (p / "mod.json").is_file())


def managed_files() -> list[deploy.Managed]:
    """The Estro layout and its Issues icon, this repo's themes, every file of its own mods, and the
    shared spirit copied into each mod that draws one.

    The layout is CONFIG_FILE, so seeded rather than owned: a layout is something a person
    rearranges in the app, and an edit made there is theirs to keep. A machine that already has it
    therefore keeps its copy when the source changes; delete `layouts/estro.json` and re-run to take
    the new one. The themes and own mods are MANAGED_FILE: this repo is their source, so a changed
    source is copied over the old one.
    """
    layouts = [
        deploy.Managed(
            path=APP_HOME / "layouts" / name,
            source=f"config/herdr-app/layouts/{name}",
            mechanism=deploy.Mechanism.CONFIG_FILE,
        )
        for name in ("estro.json", "estro-issues.svg")
    ]
    themes = [
        deploy.Managed(
            path=APP_HOME / "themes" / file.name,
            source=file.relative_to(_REPO_ROOT).as_posix(),
            mechanism=deploy.Mechanism.MANAGED_FILE,
        )
        for file in sorted((_REPO_ROOT / _THEMES).glob("*.json"))
    ]
    own = [
        deploy.Managed(
            path=MODS_DIR / file.relative_to(_OWN_MODS_DIR),
            source=file.relative_to(_REPO_ROOT).as_posix(),
            mechanism=deploy.Mechanism.MANAGED_FILE,
        )
        for name in own_mod_names()
        for file in sorted((_OWN_MODS_DIR / name).rglob("*"))
        if file.is_file() and "__pycache__" not in file.parts
    ]
    shared = [
        deploy.Managed(
            path=MODS_DIR / mod / "views" / "creature.js",
            source=_CREATURE_JS,
            mechanism=deploy.Mechanism.MANAGED_FILE,
        )
        for mod in _CREATURE_MODS
    ]
    return layouts + themes + own + shared


@task
def render_creatures(c: Context):
    """Rebuild the font Herdr draws agent states with, from the creatures' pixel maps."""
    font = _REPO_ROOT / _CREATURE_FONT
    font.parent.mkdir(parents=True, exist_ok=True)
    _ = font.write_bytes(creature_font.build((_REPO_ROOT / _CREATURE_MAPS).read_text(encoding="utf-8")))
    print(f"[herdr] wrote {_CREATURE_FONT}")


@task
def sync_shared(_c: Context):
    """Write the copies of `config/herdr-app/shared/` that each mod of this repo's holds.

    A mod cannot import outside its own folder, so code two mods need is copied into each, under
    `mods/<mod>/shared/`, as `shared/manifest.toml` lists. Edit the source, run this, and commit
    the copies with it: `tests/unit/test_herdr_shared.py` (part of `inv quality.precommit`) fails on
    a copy that differs. A standalone command, never run by the gate itself.
    """
    try:
        changed = herdr_shared.sync()
    except ValueError as error:
        raise Exit(f"[herdr] {error}") from error
    for path in changed:
        what = "wrote" if path.is_file() else "removed"
        print(f"[herdr] {what} {path.relative_to(_REPO_ROOT).as_posix()}")
    print(f"[herdr] {len(changed)} copies changed" if changed else "[herdr] every copy matches its source")


@task(help={"mod": "a folder under config/herdr-app/mods"})
def reload_mod(c: Context, mod: str = "session-panel"):
    """Put one mod of this repo's into the running Herdr and say whether it loads.

    Herdr reloads a mod as its files are written. Prints the check's answer and the window's errors.
    """
    files = [m for m in managed_files() if m.path.is_relative_to(MODS_DIR / mod)]
    if not files:
        raise Exit(f"[herdr] no mod of this repo's is called {mod}")
    for managed in files:
        _ = deploy.deploy(managed)
    checked = c.run(f"herdr-app check {MODS_DIR / mod}", hide=True, warn=True)
    status = c.run("herdr-app status", hide=True, warn=True)
    print(f"[herdr] check: {(checked.stdout + checked.stderr).strip() or checked.exited}")
    print(f"[herdr] errors: {json.loads(status.stdout)['errors'] if status.ok else status.stderr.strip()}")


@task(
    iterable=["click"],
    help={
        "transcript": "a Claude Code transcript; the newest one of this checkout when left out",
        "click": "the id of something to click, or its start; repeatable, in order",
        "status": "the agent's state: working, blocked, done or idle",
        "ids": "show what can be clicked, by id",
    },
)
def outline(_c: Context, transcript: str = "", click: list[str] | None = None, status: str = "idle", ids: bool = False):
    """Print what the session panel shows for a real session, as text, without a Herdr window."""
    if not transcript:
        folder = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(_REPO_ROOT))
        found = max(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, default=None)
        if found is None:
            raise Exit(f"[herdr] no transcript under {folder}; give --transcript")
        transcript = str(found)
    steps: list[herdr_preview.Step] = [{"click": each} for each in click or []]
    with TemporaryDirectory(prefix="herdr-tsukimori-") as tmp:
        screen = herdr_preview.render(
            Path(tmp), Path(transcript), [*steps, {"outline": True}], status=status, hide_ids=not ids
        )
    sys.stdout.buffer.write((screen["outlines"][0] + "\n").encode("utf-8"))
    print(f"[herdr] {screen['elements']} elements; unknown methods: {screen['unknown'] or 'none'}")
    if screen["missing"]:
        print(f"[herdr] nothing to click at: {', '.join(screen['missing'])}")


@task(
    help={
        "region": "window, panel, sidebar, forest, or left,top,right,bottom as fractions",
        "width": "scale down to this many pixels wide",
        "out": "where to write the picture",
    }
)
def shot(c: Context, region: str = "panel", width: int = 900, out: str = "herdr-shot.png"):
    """Picture one part of the running Herdr window, small enough to look at cheaply."""
    target = Path(out).resolve()
    with TemporaryDirectory(prefix="herdr-tsukimori-") as tmp:
        whole = Path(tmp) / "window.png"
        c.run(f'herdr-app shot "{whole}"', hide=True)
        script = _REPO_ROOT / "tasks" / "herdr_crop.py"
        c.run(f'uv run --no-project --with pillow python "{script}" "{whole}" "{target}" {region} {width}')


@task(name="pull-types")
def pull_types(_c: Context):
    """Copy Herdr's two type files from the installed app into `config/herdr-app/types/`.

    A deliberate, standalone command, never part of the gate: the files are the app's own and change
    with its version, so taking a new copy is reviewed and committed like any other regeneration.
    `types/herdr-typed.d.ts` is ours and is not touched.
    """
    source = Path.home() / ".config" / "herdr-app"
    missing = [name for name in _APP_TYPE_FILES if not (source / name).is_file()]
    if missing:
        raise Exit(f"[herdr] {', '.join(missing)} not found in {source}; start Herdr once so it writes them")
    _TYPES.mkdir(parents=True, exist_ok=True)
    for name in _APP_TYPE_FILES:
        _ = shutil.copyfile(source / name, _TYPES / name)
        print(f"[herdr] copied {name}")
