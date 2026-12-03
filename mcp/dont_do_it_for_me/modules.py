"""Load topic modules from the repo's modules/ directory.

A module is a directory with module.json plus its lessons, drills, and guard
notes. Directories whose names start with "_" are templates, not modules.
The progress flags for Neovim and git stay as they are. Lesson modes come
from the modules that are actually installed.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

VERSION = re.compile(r"^\d+\.\d+\.\d+$")
REQUIRED = (
    "name",
    "description",
    "version",
    "tags",
    "guards",
    "aliases",
    "label",
    "display",
    "mode_message",
)


class ManifestError(ValueError):
    """A module.json does not match the module spec."""


@dataclass(frozen=True)
class Module:
    name: str
    description: str
    version: str
    tags: tuple[str, ...]
    guards: tuple[str, ...]
    aliases: tuple[str, ...]
    label: str
    display: str
    mode_message: str
    always_on: bool
    order: int
    path: Path

    @property
    def tag(self) -> str:
        return f"[{self.display}]"


def modules_root() -> Path:
    override = os.environ.get("DDIFM_MODULES")
    if override:
        return Path(override).expanduser()
    candidate = Path(__file__).resolve().parents[2] / "modules"
    if candidate.is_dir():
        return candidate
    raise ManifestError(f"modules directory not found (looked at {candidate})")


def validate_manifest(data: object, *, directory: str) -> dict:
    if not isinstance(data, dict):
        raise ManifestError("module.json must be an object")
    missing = [key for key in REQUIRED if key not in data]
    if missing:
        raise ManifestError("module.json is missing " + ", ".join(missing))
    name = data["name"]
    if not isinstance(name, str) or not name or name != directory:
        raise ManifestError(
            f"module name {name!r} must match the directory {directory!r}"
        )
    version = data["version"]
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise ManifestError("version must look like 0.1.0")
    description = data["description"]
    if not isinstance(description, str) or not description.strip():
        raise ManifestError("description must be a non-empty string")
    tags = _string_list(data["tags"], "tags")
    if not tags:
        raise ManifestError("tags must list at least one tag")
    guards = _string_list(data["guards"], "guards")
    aliases = _string_list(data["aliases"], "aliases")
    for key in ("label", "display", "mode_message"):
        value = data[key]
        if not isinstance(value, str) or not value.strip():
            raise ManifestError(f"{key} must be a non-empty string")
    always_on = data.get("always_on", False)
    if not isinstance(always_on, bool):
        raise ManifestError("always_on must be true or false")
    order = data.get("order", 100)
    if not isinstance(order, int):
        raise ManifestError("order must be an integer")
    return data


def load_modules(root: Path | None = None) -> list[Module]:
    base = root or modules_root()
    found: list[Module] = []
    if not base.is_dir():
        raise ManifestError(f"modules directory not found: {base}")
    for path in sorted(base.iterdir()):
        if not path.is_dir() or path.name.startswith("_"):
            continue
        manifest_path = path / "module.json"
        if not manifest_path.is_file():
            raise ManifestError(f"{path.name} has no module.json")
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ManifestError(f"{path.name}/module.json is not valid JSON") from exc
        data = validate_manifest(data, directory=path.name)
        for filename in ("lessons.md", "drills.md"):
            if not (path / filename).is_file():
                raise ManifestError(f"{path.name} is missing {filename}")
        if data["guards"] or data.get("always_on", False):
            if not (path / "guards.md").is_file():
                raise ManifestError(f"{path.name} registers guards but has no guards.md")
        found.append(
            Module(
                name=data["name"],
                description=data["description"].strip(),
                version=data["version"],
                tags=tuple(data["tags"]),
                guards=tuple(data["guards"]),
                aliases=tuple(data["aliases"]),
                label=data["label"].strip(),
                display=data["display"].strip(),
                mode_message=data["mode_message"].strip(),
                always_on=bool(data.get("always_on", False)),
                order=int(data.get("order", 100)),
                path=path,
            )
        )
    found.sort(key=lambda item: (item.order, item.name))
    return found


def module_ids(root: Path | None = None) -> tuple[str, ...]:
    return tuple(item.name for item in load_modules(root))


def combined_modules(modules: list[Module]) -> list[Module]:
    """`/mode both` stays Neovim and git. Other modules are one subject at a time."""
    by_name = {item.name: item for item in modules}
    if "neovim" in by_name and "git" in by_name:
        return [by_name["neovim"], by_name["git"]]
    return list(modules)


def both_tag(modules: list[Module]) -> str:
    pair = combined_modules(modules)
    return "[" + "+".join(item.display for item in pair) + "]"


def both_message(modules: list[Module]) -> str:
    pair = combined_modules(modules)
    return "You're in " + " and ".join(item.label for item in pair) + " mode."


def unset_message(modules: list[Module]) -> str:
    pair = combined_modules(modules)
    return "Mode is not set. " + ", ".join(item.label for item in pair) + ", or both?"


def subject_aliases(modules: list[Module] | None = None) -> dict[str, str]:
    """Map a lesson-mode alias to the module name. Combined mode is not a subject."""
    catalog = load_modules() if modules is None else modules
    aliases: dict[str, str] = {}
    for item in catalog:
        aliases[item.name.casefold()] = item.name
        for alias in item.aliases:
            aliases[alias.casefold()] = item.name
    return aliases


def _string_list(value: object, label: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        raise ManifestError(f"{label} must be a list of strings")
    return value
