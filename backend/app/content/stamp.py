"""Recompute ``content_version`` in skills.json after a content edit.

Usage (from ``backend/``)::

    python -m app.content.stamp            # refresh the hash, keep the semver
    python -m app.content.stamp --bump minor

The hash covers skills.json (minus the version key), items.json and
misconceptions.json, so any edit that can change a diagnostic changes the
version stored on new sessions.
"""

import argparse
import json
from pathlib import Path

from app.content.loader import DEFAULT_CONTENT_DIR, VERSION_PATTERN, content_hash


def bump(semver: str, part: str | None) -> str:
    """Return ``semver`` with ``part`` (major/minor/patch) incremented, or as is."""
    major, minor, patch = (int(piece) for piece in semver.split("."))
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    if part == "patch":
        return f"{major}.{minor}.{patch + 1}"
    return semver


def stamp(content_dir: Path, part: str | None = None) -> str:
    """Write a fresh ``content_version`` into ``content_dir/skills.json``.

    Args:
        content_dir: Folder holding the content files.
        part: Optional semver part to bump.

    Returns:
        str: The new content version.

    Raises:
        ValueError: If the existing version has no semver prefix.
    """
    skills_path = content_dir / "skills.json"
    skills_doc = json.loads(skills_path.read_text(encoding="utf-8"))
    items_doc = json.loads((content_dir / "items.json").read_text(encoding="utf-8"))
    misconceptions_doc = json.loads(
        (content_dir / "misconceptions.json").read_text(encoding="utf-8")
    )
    current = str(skills_doc.get("content_version", "0.0.0+000000000000"))
    match = VERSION_PATTERN.match(current) or VERSION_PATTERN.match(
        current.split("+")[0] + "+000000000000"
    )
    if match is None:
        raise ValueError(f"content_version {current!r} has no semver prefix")
    digest = content_hash(skills_doc, items_doc, misconceptions_doc)
    version = f"{bump(match.group(1), part)}+{digest}"
    skills_doc = {
        "content_version": version,
        **{key: value for key, value in skills_doc.items() if key != "content_version"},
    }
    skills_path.write_text(
        json.dumps(skills_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return version


def main() -> None:
    """Parse CLI arguments and stamp the default content directory."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bump", choices=["major", "minor", "patch"])
    parser.add_argument("--content-dir", type=Path, default=DEFAULT_CONTENT_DIR)
    args = parser.parse_args()
    print(stamp(args.content_dir, args.bump))


if __name__ == "__main__":
    main()
