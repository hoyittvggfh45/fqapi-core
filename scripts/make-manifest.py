#!/usr/bin/env python3
"""把 core/ 里的产物写进 manifest.json（市场索引）。

用法：
    python3 scripts/make-manifest.py 2026.12.21 --notes "这版改了什么"

已有同版本条目会被替换，其余版本原样保留（市场要能往前翻）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "manifest.json"
CORE_DIR = ROOT / "core"
ARCHES = ("arm64", "armv7", "x86_64")

RAW_BASE = "https://cdn.jsdelivr.net/gh/hoyittvggfh45/fqapi-core@main/core"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("version")
    parser.add_argument("--notes", default="")
    parser.add_argument("--min-app", default=None)
    args = parser.parse_args()

    data = {"schema": 1, "updated": date.today().isoformat(), "cores": []}
    if MANIFEST.exists():
        try:
            data = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print("警告：旧 manifest 解析不了，重新生成")
        data["updated"] = date.today().isoformat()

    artifacts = {}
    for arch in ARCHES:
        path = CORE_DIR / f"fqapi_core-{args.version}-android-{arch}.so"
        if not path.exists():
            print(f"跳过 {arch}：没有 {path.name}")
            continue
        artifacts[f"android-{arch}"] = {
            "file": path.name,
            "url": f"{RAW_BASE}/{path.name}",
            "size": path.stat().st_size,
            "sha256": sha256_of(path),
        }
    if not artifacts:
        print(f"错误：core/ 里没有 {args.version} 的产物")
        return 1

    release = {
        "id": args.version,
        "version": args.version,
        "released": date.today().isoformat(),
        "min_app": args.min_app or args.version,
        "notes": args.notes,
        "artifacts": artifacts,
    }

    cores = [item for item in data.get("cores", []) if item.get("id") != args.version]
    cores.insert(0, release)
    data["cores"] = cores

    MANIFEST.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"manifest.json：{len(cores)} 个版本，最新 v{args.version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
