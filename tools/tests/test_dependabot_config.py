"""Every Dependabot update entry must point at a directory that holds its ecosystem's manifest.

Dependabot reports a missing manifest as a failed run on the Dependabot tab instead of failing any
CI job, so a wrong ``directory`` goes unnoticed (the npm entry once pointed at ``/``, which has no
package.json, and never opened a single version-update pull request).
"""

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text())

# Files that Dependabot reads for each ecosystem used here. "github-actions" reads workflow files
# under .github/workflows (and action.yml files) rather than a fixed manifest name.
MANIFESTS = {
    "npm": ("package.json",),
    "pip": ("requirements.txt", "pyproject.toml", "setup.py", "Pipfile"),
}


def _directories(update: dict) -> list[str]:
    directories = update.get("directories") or [update["directory"]]
    return list(directories)


def _cases():
    for update in CONFIG["updates"]:
        for directory in _directories(update):
            yield pytest.param(
                update["package-ecosystem"],
                directory,
                id=f"{update['package-ecosystem']}:{directory}",
            )


@pytest.mark.parametrize(("ecosystem", "directory"), list(_cases()))
def test_update_directory_holds_a_manifest(ecosystem, directory):
    folder = ROOT / directory.lstrip("/")
    assert folder.is_dir(), f"{directory} does not exist"
    if ecosystem == "github-actions":
        assert list((ROOT / ".github/workflows").glob("*.yml")), "no workflows to update"
        return
    names = MANIFESTS[ecosystem]
    assert any((folder / name).is_file() for name in names), (
        f"{directory} has none of {names}; Dependabot cannot find a dependency file there"
    )


def test_every_ecosystem_has_a_known_manifest_rule():
    known = set(MANIFESTS) | {"github-actions"}
    assert {update["package-ecosystem"] for update in CONFIG["updates"]} <= known
