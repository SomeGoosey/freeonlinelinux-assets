#!/usr/bin/env python3
"""Split the large freeonlinelinux assets into jsDelivr-friendly parts.

GitHub/jsDelivr do not serve files above ~20 MB through the CDN, so the
snapshot and disk assets live here as <=16 MiB parts. The browser downloads
the parts in order, writes them to OPFS as one byte-identical file, and can
resume after an interruption from the partial file size.

Usage:
  python3 tools/split-assets.py [--source-dir DIR] [--out-dir DIR]
"""
import argparse
import hashlib
import json
import os
import sys

ASSETS = ["snapshot.zst", "snapshot-lxqt.zst", "debian.img.gz"]
DEFAULT_SOURCE_DIR = "/home/yugmaj2139/Documents/Default Project/linux-in-node-v86"
PART_SIZE = 16 * 1024 * 1024
BLOCK_SIZE = 1024 * 1024


def split_one(source_path, out_dir, name):
    total_hash = hashlib.sha256()
    total_size = 0
    parts = []
    part_index = 0

    with open(source_path, "rb") as src:
        while True:
            part_name = f"{name}.part{part_index:04d}"
            part_path = os.path.join(out_dir, part_name)
            part_hash = hashlib.sha256()
            part_size = 0
            with open(part_path, "wb") as part:
                while part_size < PART_SIZE:
                    block = src.read(min(BLOCK_SIZE, PART_SIZE - part_size))
                    if not block:
                        break
                    part.write(block)
                    part_hash.update(block)
                    total_hash.update(block)
                    part_size += len(block)
                    total_size += len(block)
            if part_size == 0:
                os.unlink(part_path)
                break
            parts.append({
                "file": part_name,
                "size": part_size,
                "sha256": part_hash.hexdigest(),
            })
            part_index += 1
            if part_size < PART_SIZE:
                break

    expected_size = os.path.getsize(source_path)
    if total_size != expected_size:
        raise SystemExit(f"{name}: wrote {total_size} bytes, expected {expected_size}")

    # Drop stale higher-numbered parts from an earlier, larger generation.
    stale_prefix = f"{name}.part"
    for entry in os.listdir(out_dir):
        if entry.startswith(stale_prefix) and entry not in {p["file"] for p in parts}:
            os.unlink(os.path.join(out_dir, entry))

    return {
        "size": total_size,
        "sha256": total_hash.hexdigest(),
        "parts": parts,
    }


def main():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", default=DEFAULT_SOURCE_DIR)
    parser.add_argument("--out-dir", default=os.path.join(repo_root, "v1"))
    parser.add_argument("--version", default="v1")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    manifest = {
        "version": args.version,
        "partSize": PART_SIZE,
        "assets": {},
    }
    for name in ASSETS:
        source_path = os.path.join(args.source_dir, name)
        if not os.path.isfile(source_path):
            raise SystemExit(f"missing source asset: {source_path}")
        manifest["assets"][name] = split_one(source_path, args.out_dir, name)
        asset = manifest["assets"][name]
        print(f"{name}: {asset['size']} bytes in {len(asset['parts'])} parts")

    manifest_path = os.path.join(args.out_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"wrote {manifest_path}")


if __name__ == "__main__":
    main()
