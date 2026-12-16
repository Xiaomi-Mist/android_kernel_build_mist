#!/usr/bin/env python3
"""Stage the stock Mist audio module set after checking the candidate module ABI."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import shutil
import subprocess


def symbols(path, option):
    result = subprocess.run(["modprobe", option, str(path)], capture_output=True, text=True)
    if option == "--show-exports" and result.returncode and "No data available" in result.stderr:
        return {}
    result.check_returncode()
    return {name: int(crc, 16) for crc, name in (line.split() for line in result.stdout.splitlines())}


def sha256(path):
    with path.open("rb") as module:
        return hashlib.file_digest(module, "sha256").hexdigest()


def verify(paths, symvers):
    exports = defaultdict(set)
    for line in symvers.read_text().splitlines():
        crc, symbol, provider, *_ = line.split()
        if provider == "vmlinux":
            exports[symbol].add(int(crc, 16))
    with ThreadPoolExecutor(max_workers=8) as pool:
        for entries in pool.map(lambda path: symbols(path, "--show-exports"), paths):
            for symbol, crc in entries.items():
                exports[symbol].add(crc)
        checked = 0
        for path, imports in zip(paths, pool.map(lambda path: symbols(path, "--dump-modversions"), paths)):
            for symbol, crc in imports.items():
                if exports.get(symbol) != {crc}:
                    raise SystemExit(f"{path.name}: {symbol} needs {crc:#010x}, providers have {exports.get(symbol)}")
                checked += 1
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock_vendor_dlkm", type=Path)
    parser.add_argument("candidate_modules", type=Path)
    parser.add_argument("gki_symvers", type=Path)
    parser.add_argument("output_modules", type=Path)
    args = parser.parse_args()
    if args.output_modules.exists():
        parser.error("output_modules must be a new path outside the active Lineage checkout")
    stock = {}
    manifest = Path(__file__).with_name("stock-audio.sha256")
    for line in manifest.read_text().splitlines():
        digest, name = line.split()
        module = args.stock_vendor_dlkm / name
        if sha256(module) != digest:
            raise SystemExit(f"Incorrect HyperOS 4 audio module: {module}")
        stock[name] = module

    modules = defaultdict(list)
    replaced = set()
    for path in sorted(args.candidate_modules.glob("*/*.ko")):
        replacement = stock.get(path.name)
        if replacement is not None:
            modules[path.parent.name].append(replacement)
            replaced.add(path.name)
        else:
            modules[path.parent.name].append(path)
    if replaced != stock.keys() or set(modules) != {"vendor_boot", "vendor_dlkm", "system_dlkm"}:
        raise SystemExit(f"Incomplete Mist module input, missing audio modules: {sorted(stock.keys() - replaced)}")
    vendor_names = {module.name for module in modules["vendor_dlkm"]}
    if not stock.keys() <= vendor_names:
        raise SystemExit(f"Missing vendor_dlkm audio modules: {sorted(stock.keys() - vendor_names)}")

    paths = list(dict.fromkeys(path for partition in modules.values() for path in partition))
    total = verify(paths, args.gki_symvers)
    early = verify(modules["vendor_boot"], args.gki_symvers)
    shutil.copytree(args.candidate_modules, args.output_modules)
    for partition, files in modules.items():
        for path in files:
            if path.name in stock:
                destination = args.output_modules / partition / path.name
                shutil.copy2(path, destination)
                if sha256(destination) != sha256(path):
                    raise SystemExit(f"Copy failed: {destination}")
    print(f"Verified {len(stock)} checksum-pinned stock audio modules.")
    print(f"Resolved {total} versioned imports across the candidate and {early} within vendor_boot alone.")


if __name__ == "__main__":
    main()
