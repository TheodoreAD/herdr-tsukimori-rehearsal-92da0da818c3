"""Every task this repository has: repo-tasks' shared ones, and the Herdr ones under `inv herdr.*`.

A package, not a `tasks.py`: the Herdr modules live in this folder, and a `tasks.py` beside it would
shadow the package, so invoke would load the file and none of them could be imported.
"""

# pyright: reportImportCycles=false
# This package imports its submodules to build the Collection below, and those do `from . import <sibling>`:
# a cycle only in the checker's graph, which Python resolves at runtime. Suppressed here, in the one file
# that structurally trips it, so `failOnWarnings` stays on and the rule stays live for every other file.

from invoke import Collection
from repo_tasks import ns

from . import herdr

ns.add_collection(Collection.from_module(herdr), name="herdr")
