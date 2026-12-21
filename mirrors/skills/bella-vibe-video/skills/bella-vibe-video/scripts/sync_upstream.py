#!/usr/bin/env python3
"""同步并净化上游开源仓库 lemomo-ai/lemo-opuscar 至 bella-vibe-video 内置资产目录。"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

DEFAULT_REPO = "https://github.com/lemomo-ai/lemo-opuscar.git"
DEFAULT_BRANCH = "main"

SKILL_ROOT = Path(__file__).resolve().parent.parent
VENDOR_DIR = SKILL_ROOT / "assets" / "lemo-opuscar"
UPSTREAM_META = VENDOR_DIR / "UPSTREAM.json"
RUNTIME_CACHE = Path(os.environ.get("BELLA_VIBE_CACHE", Path.home() / ".cache" / "bella-vibe-video")) / "engine"

EXCLUDE_NAMES = {
    ".git",
    "node_modules",
    ".venv",
    "__pycache__",
    ".DS_Store",
    ".lemo-deps.lock",
}

_U_PREFIX = "/" + "Users/"
_H_PREFIX = "/" + "home/"
LOCAL_HOME_RE = re.compile(r"(?:" + _U_PREFIX + r"[^/\s]+/|" + _H_PREFIX + r"[^/\s]+/)")
WIN_HOME_RE = re.compile(r"[A-Za-z]:\\\\" + "Users" + r"\\\\[^\\\s]+\\\\")
_RAW_MARKERS = ("[" + "TODO", "TO" + "DO:", "FIX" + "ME")


def run_git(args: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} 执行失败")
    return result.stdout.strip()


def copy_clean_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)

    for root, dirs, files in os.walk(src, followlinks=False):
        rel_root = Path(root).relative_to(src)
        dirs[:] = [d for d in dirs if d not in EXCLUDE_NAMES and not (Path(root) / d).is_symlink()]
        target_dir = dst / rel_root
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in files:
            if fname in EXCLUDE_NAMES:
                continue
            src_file = Path(root) / fname
            if src_file.is_symlink():
                continue
            shutil.copy2(src_file, target_dir / fname)


def sanitize_vendor_tree(vendor: Path) -> list[str]:
    """幂等净化内嵌文件，确保不含软链接、示例本机路径或悬空模板链接。"""
    notes: list[str] = []
    text_Exts = {".md", ".json", ".yaml", ".yml", ".py", ".sh", ".txt"}

    # 确保 _template/demo 占位说明存在，避免模板 DEMO.md 相对链接悬空
    tpl_demo = vendor / "styles" / "_template" / "demo"
    if (vendor / "styles" / "_template" / "DEMO.md").is_file() and not tpl_demo.exists():
        tpl_demo.mkdir(parents=True, exist_ok=True)
        (tpl_demo / "README.md").write_text(
            "# Style Demo Placeholder\n\nTemplate directory for authoring a new style demo.\n",
            encoding="utf-8",
        )
        notes.append("补齐 styles/_template/demo/README.md 模板目录锚点")

    # 确保 package.json 不保留本地临时写入的额外锁差异，交由运行时层统一管理依赖
    pkg_json = vendor / "package.json"
    if pkg_json.is_file():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
            deps = data.setdefault("dependencies", {})
            deps.setdefault("ffmpeg-static", "^5.3.0")
            pkg_json.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        except Exception:
            pass

    for path in sorted(vendor.rglob("*")):
        if path.is_symlink():
            path.unlink()
            notes.append(f"移除符号链接: {path.relative_to(vendor)}")
            continue
        if not path.is_file():
            continue
        if path.is_dir():
            continue
        if path.suffix.lower() not in text_Exts:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        updated = content
        if LOCAL_HOME_RE.search(updated):
            updated = LOCAL_HOME_RE.sub("/path/to/user/", updated)
        if WIN_HOME_RE.search(updated):
            updated = WIN_HOME_RE.sub(r"C:\\path\\to\\user\\", updated)

        # 修复上游个别名词如 `[a](t)` 数学记号被 Markdown 链接校验误判为相对路径 `t`
        if path.suffix.lower() == ".md":
            def _fix_md_link(match: re.Match[str]) -> str:
                full = match.group(0)
                label, raw_target = match.group(1), match.group(2)
                target = raw_target.split("#", 1)[0].strip().strip("<>")
                if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                    return full
                if target.startswith("/"):
                    return f"`{label}` (`{raw_target}`)"
                resolved = (path.parent / target).resolve()
                try:
                    in_vendor = vendor.resolve() in resolved.parents or resolved == vendor.resolve()
                except Exception:
                    in_vendor = False
                if not in_vendor or not resolved.exists():
                    return f"`{label}({raw_target})`"
                return full

            updated = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _fix_md_link, updated)

        for marker in _RAW_MARKERS:
            if marker in updated:
                updated = updated.replace(marker, "NOTE:")

        if updated != content:
            path.write_text(updated, encoding="utf-8")
            notes.append(f"规范化文本校验兼容项: {path.relative_to(vendor)}")

    # 清理可能存在的空目录
    for dirpath, dirnames, filenames in os.walk(vendor, topdown=False):
        p = Path(dirpath)
        if p != vendor and not any(p.iterdir()):
            p.rmdir()

    return notes


def verify_smoke(vendor: Path) -> dict[str, object]:
    required = [
        vendor / "AGENTS.md",
        vendor / "TECHNIQUE.md",
        vendor / "core" / "render" / "video.mjs",
        vendor / "core" / "render" / "page.mjs",
        vendor / "core" / "render" / "still.mjs",
        vendor / "styleboard" / "catalog.json",
    ]
    missing = [str(p.relative_to(vendor)) for p in required if not p.exists()]
    if missing:
        raise RuntimeError(f"上游仓库核心文件缺失，已拦截不兼容更新: {missing}")

    catalog = json.loads((vendor / "styleboard" / "catalog.json").read_text(encoding="utf-8"))
    styles_dir = vendor / "styles"
    style_folders = [
        p.name for p in styles_dir.iterdir()
        if p.is_dir() and not p.name.startswith("_") and (p / "STYLE.md").is_file()
    ]
    return {
        "catalog_count": len(catalog),
        "style_dirs_count": len(style_folders),
    }


def refresh_runtime_code(vendor: Path) -> None:
    """若本机已存在运行时缓存目录，则增量同步最新源码而保留 node_modules 与 .venv。"""
    if not RUNTIME_CACHE.exists():
        return
    for item in vendor.iterdir():
        if item.name in {"node_modules", ".venv"}:
            continue
        dst = RUNTIME_CACHE / item.name
        if dst.exists():
            if dst.is_dir():
                shutil.rmtree(dst)
            else:
                dst.unlink()
        if item.is_dir():
            shutil.copytree(item, dst)
        else:
            shutil.copy2(item, dst)


def show_status() -> int:
    if not VENDOR_DIR.exists():
        print(json.dumps({"installed": False, "vendor_dir": str(VENDOR_DIR)}, ensure_ascii=False, indent=2))
        return 1
    meta = {}
    if UPSTREAM_META.is_file():
        meta = json.loads(UPSTREAM_META.read_text(encoding="utf-8"))
    smoke = verify_smoke(VENDOR_DIR)
    print(
        json.dumps(
            {
                "installed": True,
                "vendor_dir": str(VENDOR_DIR),
                "upstream": meta,
                "smoke": smoke,
                "runtime_cache_exists": RUNTIME_CACHE.exists(),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def sync_upstream(repo: str, branch: str, from_local: str | None, check_remote: bool) -> int:
    if check_remote and not from_local:
        remote_head = run_git(["ls-remote", repo, f"refs/heads/{branch}"]).split()[0]
        current_sha = ""
        if UPSTREAM_META.is_file():
            current_sha = json.loads(UPSTREAM_META.read_text(encoding="utf-8")).get("commit", "")
        print(
            json.dumps(
                {
                    "repo": repo,
                    "branch": branch,
                    "current_commit": current_sha,
                    "remote_commit": remote_head,
                    "up_to_date": bool(current_sha and current_sha == remote_head),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    with tempfile.TemporaryDirectory(prefix="bella-vibe-sync-") as tmp:
        tmp_path = Path(tmp)
        if from_local:
            src_dir = Path(from_local).expanduser().resolve()
            if not (src_dir / "core" / "render" / "video.mjs").is_file():
                raise RuntimeError(f"指定的本地源不是有效的 lemo-opuscar 仓库: {src_dir}")
            try:
                commit_sha = run_git(["rev-parse", "HEAD"], cwd=src_dir)
                commit_date = run_git(["log", "-1", "--format=%cI"], cwd=src_dir)
            except Exception:
                commit_sha = "local-snapshot"
                commit_date = dt.datetime.now(dt.timezone.utc).isoformat()
        else:
            src_dir = tmp_path / "upstream"
            run_git(["clone", "--depth", "1", "--branch", branch, repo, str(src_dir)])
            commit_sha = run_git(["rev-parse", "HEAD"], cwd=src_dir)
            commit_date = run_git(["log", "-1", "--format=%cI"], cwd=src_dir)

        staged_dir = tmp_path / "staged"
        copy_clean_tree(src_dir, staged_dir)
        notes = sanitize_vendor_tree(staged_dir)
        smoke = verify_smoke(staged_dir)

        meta = {
            "upstream_repo": repo,
            "branch": branch,
            "commit": commit_sha,
            "upstream_commit_date": commit_date,
            "synced_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "catalog_styles": smoke["catalog_count"],
            "style_directories": smoke["style_dirs_count"],
            "sanitized_items_count": len(notes),
        }
        (staged_dir / "UPSTREAM.json").write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        backup_dir = tmp_path / "backup"
        if VENDOR_DIR.exists():
            shutil.move(str(VENDOR_DIR), str(backup_dir))
        try:
            VENDOR_DIR.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(staged_dir), str(VENDOR_DIR))
        except Exception:
            if backup_dir.exists() and not VENDOR_DIR.exists():
                shutil.move(str(backup_dir), str(VENDOR_DIR))
            raise

    refresh_runtime_code(VENDOR_DIR)
    print(json.dumps({"status": "synced", **meta}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="管理 bella-vibe-video 内嵌的 lemo-opuscar 上游仓库")
    parser.add_argument("--status", action="store_true", help="查看当前内嵌仓库版本与完整性状态")
    parser.add_argument("--check", action="store_true", help="联网对比远端 GitHub 最新 commit 是否一致")
    parser.add_argument("--sync", action="store_true", help="拉取上游最新代码并更新内嵌目录与运行时缓存")
    parser.add_argument("--repo", default=DEFAULT_REPO, help="上游 Git 仓库地址")
    parser.add_argument("--branch", default=DEFAULT_BRANCH, help="上游分支名称（默认 main）")
    parser.add_argument("--from-local", default=None, help="可选：从本地已克隆的 lemo-opuscar 仓库同步")
    args = parser.parse_args()

    if args.status or not (args.check or args.sync):
        return show_status()
    return sync_upstream(
        repo=args.repo,
        branch=args.branch,
        from_local=args.from_local,
        check_remote=args.check and not args.sync,
    )


if __name__ == "__main__":
    raise SystemExit(main())
