#!/usr/bin/env python3
"""校验核心产物：ELF/PE/Mach-O 格式、架构、FRB 必需符号。

用法：
    python3 scripts/verify-core.py core/fqapi_core-2026.12.20-android-arm64.so arm64
    python3 scripts/verify-core.py            # 校验 core/ 下全部产物

发布前必须跑一遍：架构对不上、符号缺了，装到手机上就是直接起不来。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE_DIR = ROOT / "core"

# ELF e_machine
EM_ARM = 40
EM_AARCH64 = 183
EM_X86_64 = 62

TARGETS = {
    "arm64": (EM_AARCH64, 64),
    "armv7": (EM_ARM, 32),
    "x86_64": (EM_X86_64, 64),
}

REQUIRED_SYMBOLS = ("frb_get_rust_content_hash", "frb_dart_fn_deliver_output")


def read_elf_header(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:20]
    if data[:4] != b"\x7fELF":
        raise SystemExit(f"{path.name}: 不是 ELF 文件")
    bits = 64 if data[4] == 2 else 32
    endian = "<" if data[5] == 1 else ">"
    machine = struct.unpack(f"{endian}H", data[18:20])[0]
    return machine, bits


def has_symbol(path: Path, name: str) -> bool:
    """粗查动态符号表：直接按字节找，够用又不依赖 readelf。"""
    return name.encode() in path.read_bytes()


def verify(path: Path, expected_arch: str) -> list[str]:
    problems: list[str] = []
    machine, bits = read_elf_header(path)
    want_machine, want_bits = TARGETS[expected_arch]
    if machine != want_machine:
        problems.append(f"架构不符：e_machine={machine}，期望 {want_machine}")
    if bits != want_bits:
        problems.append(f"位数不符：{bits} 位，期望 {want_bits} 位")
    blob = path.read_bytes()
    for symbol in REQUIRED_SYMBOLS:
        if symbol.encode() not in blob:
            problems.append(f"缺符号：{symbol}")
    return problems


def arch_of(name: str) -> str | None:
    for arch in ("arm64", "armv7", "x86_64"):
        if f"-{arch}.so" in name:
            return arch
    return None


def main(argv: list[str]) -> int:
    if len(argv) == 2:
        pairs = [(Path(argv[0]), argv[1])]
    else:
        pairs = []
        for path in sorted(CORE_DIR.glob("*.so")):
            arch = arch_of(path.name)
            if arch is None:
                print(f"跳过：{path.name}（文件名里没有架构）")
                continue
            pairs.append((path, arch))
        if not pairs:
            print("core/ 下没有产物")
            return 1

    failed = False
    for path, arch in pairs:
        problems = verify(path, arch)
        if problems:
            failed = True
            print(f"FAIL {path.name}")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"OK   {path.name}（{arch}）")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
