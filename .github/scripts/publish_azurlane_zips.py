#!/usr/bin/env python3
"""Build the portrait-only and full Azur Lane downloads."""

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import publish_work_zips as pub
from check import parse_checklist, resolve_image

WORK_NAME = "碧蓝航线"
PORTRAITS_ASSET = "azur-lane-portraits.zip"
FULL_ASSET = "azur-lane.zip"


def build_portraits_zip(work_dir: Path, dest: Path) -> dict:
    manifest = work_dir / pub.MANIFEST_NAME
    text = manifest.read_text(encoding="utf-8")
    work_dir = work_dir.resolve()
    images = set()
    for entry in parse_checklist(text):
        if not entry["checked"]:
            continue
        relative = entry["image_path"] or ""
        image = resolve_image(work_dir, relative)
        if (
            image is None
            or image.parent != work_dir
            or Path(relative).parts != (image.name,)
            or not pub.is_image(image)
        ):
            raise ValueError(f"{manifest.name} 第 {entry['lineno']} 行：角色立绘路径无效：{relative}")
        images.add(image)

    with tempfile.TemporaryDirectory() as temp:
        staged = Path(temp) / work_dir.name
        staged.mkdir()
        (staged / manifest.name).symlink_to(work_dir / manifest.name)
        for image in images:
            (staged / image.name).symlink_to(image)
        return pub.build_zip(staged, dest)


def build_downloads(work_dir: Path, out_dir: Path) -> list[dict]:
    portraits = build_portraits_zip(work_dir, out_dir / PORTRAITS_ASSET)
    full = pub.build_zip(work_dir, out_dir / FULL_ASSET)
    portraits["work"] = f"{WORK_NAME} · 仅本体立绘"
    full["work"] = f"{WORK_NAME} · 本体立绘＋皮肤"
    return [portraits, full]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "out" / "work-zips")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()

    summaries = build_downloads(ROOT / "images" / WORK_NAME, args.out)
    repo = pub.default_repo()
    notes = args.out / "RELEASE_NOTES.md"
    pub.write_release_notes(summaries, notes, repo, ascii_names=True)
    for item in summaries:
        print(f"{item['name']}：{item['images']} 张，{pub.format_size(item['bytes'])}", flush=True)
    if args.publish:
        pub.publish(summaries, notes, repo)


if __name__ == "__main__":
    main()
