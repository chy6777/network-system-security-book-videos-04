#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将 .part001 / .part002 ... 分片无损合并为原文件，并自动做 SHA-256 校验。

用法示例：
  1) 合并单个文件的所有分片（把 part001 路径传给脚本即可）：
     python merge_parts.py "payload/assets/videos/xxx.mp4.part001"

  2) 合并某个目录（含子目录）里找到的所有分片组：
     python merge_parts.py .

  3) 指定输出位置（文件名仍会自动去掉 .part001 后缀）：
     python merge_parts.py "xxx.mp4.part001" --output-dir ./merged

  4) 合并成功后删除分片（可选，默认保留）：
     python merge_parts.py "xxx.mp4.part001" --clean-parts
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

PART_RE = re.compile(r"^(?P<base>.+)\.part(?P<num>\d{3,})$")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_manifests(extra_paths):
    candidates = [Path.cwd(), Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent]
    for p in extra_paths:
        rp = p.resolve()
        candidates.extend([rp.parent, rp.parent.parent])
    seen = set()
    out = []
    for c in candidates:
        try:
            key = c.resolve()
        except OSError:
            continue
        if key in seen or not c.is_dir():
            continue
        seen.add(key)
        for m in c.glob("manifest.json"):
            out.append(m)
        for m in c.glob("*/manifest.json"):
            out.append(m)
    return out


def load_expected_hashes(extra_paths):
    """返回 repo_path -> (expected_sha256, part_sha256_list) 映射。"""
    mapping = {}
    for mp in find_manifests(extra_paths):
        try:
            data = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            continue
        owner = data.get("owner", "chy6777")
        for entry in data.get("files", []):
            mapping[entry["path"]] = (
                entry.get("sha256"),
                entry.get("part_sha256", []),
                entry.get("repo"),
                owner,
            )
    return mapping


def collect_groups(inputs):
    """返回 {base_key: [part1_path, part2_path, ...]}"""
    first_parts = set()
    dirs = []
    explicit_bases = {}

    for raw in inputs:
        p = Path(raw)
        if not p.exists():
            raise FileNotFoundError(f"路径不存在：{p}")
        if p.is_dir():
            dirs.append(p)
        else:
            m = PART_RE.match(p.name)
            if not m:
                raise ValueError(f"不是有效的分片文件名（应以 .part001 结尾）：{p}")
            num = int(m.group("num"))
            if num != 1:
                # 用户传了 part002 也可以自动定位到 part001
                part1 = p.with_name(f"{m.group('base')}.part001")
                p = part1
            first_parts.add(p.resolve())

    for d in dirs:
        for p in d.rglob("*.part001"):
            first_parts.add(p.resolve())

    groups = {}
    for part1 in sorted(first_parts, key=lambda x: str(x)):
        base_name = PART_RE.match(part1.name).group("base")
        parts = []
        n = 1
        while True:
            candidate = part1.with_name(f"{base_name}.part{n:03d}")
            # 同时兼容超过 999 片时的 4 位命名（本仓库实际最多 7 片，不会触发）
            if not candidate.exists():
                candidate = part1.with_name(f"{base_name}.part{n:04d}")
            if not candidate.exists():
                break
            parts.append(candidate)
            n += 1
        if len(parts) < 2:
            print(f"[跳过] 只找到 1 个分片，无需合并：{part1.name}（请确认其它 .part 文件已下载完整）")
            continue
        # 若数字编号不连续（例如缺了 part002），后面合并前会报错
        expected_nums = []
        for pp in parts:
            mm = PART_RE.match(pp.name)
            expected_nums.append(int(mm.group("num")))
        if expected_nums != list(range(1, len(parts) + 1)):
            raise RuntimeError(f"分片编号不连续：{part1} -> {expected_nums}")
        key = part1.with_name(base_name)
        groups[key] = parts
    return groups


def merge_one(base_path: Path, parts, output_dir: Path = None, expected=None, clean_parts=False):
    # expected: (sha256, part_sha256_list, repo, owner)
    expected_sha, part_shas = None, []
    if expected:
        expected_sha, part_shas = expected[0], expected[1]

    if part_shas and len(part_shas) == len(parts):
        for idx, (pp, want) in enumerate(zip(parts, part_shas), 1):
            got = sha256_file(pp)
            if got != want:
                raise RuntimeError(f"第 {idx} 个分片校验失败（文件可能下载不完整）：{pp}")

    out_path = (output_dir / base_path.name) if output_dir else base_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.resolve() in [p.resolve() for p in parts]:
        raise RuntimeError(f"输出路径与分片冲突：{out_path}")

    h = hashlib.sha256()
    tmp_path = out_path.with_name(out_path.name + ".merging.tmp")
    total = sum(p.stat().st_size for p in parts)
    written = 0
    try:
        with open(tmp_path, "wb") as out:
            for pp in parts:
                with open(pp, "rb") as inp:
                    for chunk in iter(lambda: inp.read(4 * 1024 * 1024), b""):
                        out.write(chunk)
                        h.update(chunk)
                        written += len(chunk)
        if out_path.exists():
            out_path.unlink()
        tmp_path.replace(out_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()

    digest = h.hexdigest()
    if expected_sha and digest.lower() != expected_sha.lower():
        raise RuntimeError(f"合并后 SHA-256 不匹配！期望 {expected_sha}，实际 {digest}")
    if out_path.stat().st_size != total:
        raise RuntimeError(f"合并后文件大小异常：{out_path}")

    print(f"[成功] {out_path}")
    print(f"       大小：{total / 1024 / 1024:.2f} MiB，SHA-256：{digest}" + ("（已校验）" if expected_sha else ""))
    if clean_parts:
        for pp in parts:
            pp.unlink()
        print(f"       已删除 {len(parts)} 个分片")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="合并 .part001 等分片并校验完整性")
    ap.add_argument("paths", nargs="*", default=["."], help=".part001 文件路径，或包含分片的目录（默认当前目录）")
    ap.add_argument("--output-dir", help="合并结果输出目录（默认放在 part001 同目录）")
    ap.add_argument("--sha256", help="期望的原文件 SHA-256（可选；有 manifest.json 时自动校验）")
    ap.add_argument("--clean-parts", action="store_true", help="合并并校验成功后删除分片文件")
    args = ap.parse_args()

    raw_inputs = [Path(p) for p in (args.paths or ["."])]
    # 展开可能传入的目录，但给 load_expected_hashes 传原路径即可
    groups = collect_groups(raw_inputs)
    if not groups:
        print("没有找到可合并的分片（需要存在同名的 .part001、.part002 ... 至少 2 个文件）。")
        sys.exit(1)

    hashes = load_expected_hashes(raw_inputs)
    output_dir = Path(args.output_dir) if args.output_dir else None

    for base_path, parts in groups.items():
        # 尝试用 manifest 匹配：先按相对 payload 的路径匹配
        expected = None
        parts_str = [str(p).replace("\\", "/") for p in parts]
        for orig_rel, info in hashes.items():
            if any(s.endswith("payload/" + orig_rel + ".part001") for s in parts_str):
                expected = info
                break
        if not expected:
            # 手动下载到普通文件夹时，按原文件名匹配（确保只有一个候选才采用）
            base_filename = Path(parts[0].name[: -len(".part001")]).name
            candidates = [
                info for orig_rel, info in hashes.items()
                if orig_rel.rsplit("/", 1)[-1] == base_filename
            ]
            if len(candidates) == 1:
                expected = candidates[0]
        if not expected and args.sha256 and len(groups) == 1:
            expected = (args.sha256, [])
        merge_one(base_path, parts, output_dir, expected, args.clean_parts)


if __name__ == "__main__":
    main()
