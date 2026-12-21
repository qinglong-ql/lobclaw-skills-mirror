#!/usr/bin/env python3
"""bella-vibe-video 命令行引擎：环境准备、智能风格匹配、4K 工程初始化、静帧抽检与 4K 全屏/透明底渲染。"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
VENDOR_DIR = SKILL_ROOT / "assets" / "lemo-opuscar"
STARTER_DIR = SKILL_ROOT / "assets" / "templates" / "broll-4k-starter"
RENDER_MJS = Path(__file__).resolve().parent / "render_4k.mjs"
CACHE_ROOT = Path(os.environ.get("BELLA_VIBE_CACHE", Path.home() / ".cache" / "bella-vibe-video"))
ENGINE_DIR = CACHE_ROOT / "engine"

ASPECT_MAP = {
    "16:9": "3840x2160",
    "9:16": "2160x3840",
    "1:1": "2160x2160",
    "4:3": "2880x2160",
    "3:4": "2160x2880",
    "21:9": "3840x1646",
}

GALLERY_URL = "https://lemomo-ai.github.io/lemo-opuscar/"

# 语义维度关键词权重映射，辅助从 99 种风格中为口播匹配结构同构的视觉风格
STYLE_AFFINITY = {
    "desktop-flythrough": ["工具", "软件", "界面", "应用", "协作", "群聊", "看板", "卡片", "办公", "产品", "Agent", "智能体"],
    "swiss-motion": ["排名", "榜单", "从夯到拉", "对比", "第一", "总结", "要点", "分类", "维度", "评分"],
    "dark-keynote": ["模型", "发布", "底层", "性能", "领先", "身位", "架构", "科技", "开发者", "算力"],
    "iso-infographic": ["流程", "分工", "生态", "系统", "联动", "交接", "后台", "链路", "拆解"],
    "dataviz": ["价格", "额度", "数据", "增长", "比例", "统计", "成本", "分数", "指标"],
    "ascii-crt": ["命令行", "终端", "代码", "程序员", "CLI", "极客", "脚本"],
    "ipad-sketch": ["学习", "小白", "入门", "笔记", "路线", "教程", "规划", "解释"],
    "teardown": ["硬件", "内部", "拆解", "结构", "零件", "原理"],
    "satellite-briefing": ["全球", "海外", "地图", "航线", "航班", "地理"],
}


def resolve_size(aspect_or_size: str) -> str:
    val = aspect_or_size.strip()
    if val in ASPECT_MAP:
        return ASPECT_MAP[val]
    if re.fullmatch(r"\d+x\d+", val):
        return val
    raise ValueError(f"不支持的画幅或尺寸 {aspect_or_size!r}，可选 {list(ASPECT_MAP)} 或 WxH")


def find_node_runtime() -> tuple[list[str], dict[str, str]]:
    """查找 Node 20+，若系统无全局 node 则在 macOS 自动探测 Electron 运行时并启用 ELECTRON_RUN_AS_NODE=1。"""
    env = dict(os.environ)
    explicit = env.get("BELLA_NODE_BIN")
    if explicit and Path(explicit).is_file():
        return [explicit], env

    for candidate in [shutil.which("node"), "/opt/homebrew/bin/node", "/usr/local/bin/node"]:
        if candidate and Path(candidate).is_file():
            try:
                out = subprocess.check_output([candidate, "-p", "process.versions.node.split('.')[0]"], text=True).strip()
                if int(out) >= 20:
                    return [candidate], env
            except Exception:
                pass

    electron_apps = [
        "/Applications/ZCode.app/Contents/MacOS/ZCode",
        "/Applications/Antigravity.app/Contents/MacOS/Electron",
        "/Applications/Antigravity.app/Contents/MacOS/Antigravity",
        "/Applications/Cursor.app/Contents/MacOS/Cursor",
        "/Applications/Visual Studio Code.app/Contents/MacOS/Electron",
        "/Applications/Trae CN.app/Contents/MacOS/Electron",
    ]
    for app_bin in electron_apps:
        if Path(app_bin).is_file():
            test_env = dict(env)
            test_env["ELECTRON_RUN_AS_NODE"] = "1"
            try:
                out = subprocess.check_output(
                    [app_bin, "-p", "process.versions.node.split('.')[0]"],
                    env=test_env,
                    stderr=subprocess.DEVNULL,
                    text=True,
                ).strip()
                if int(out) >= 20:
                    return [app_bin], test_env
            except Exception:
                continue

    raise RuntimeError("未找到可用的 Node 20+ 运行时，请安装 Node.js 20+ 或设置 BELLA_NODE_BIN")


def find_chrome_binary() -> str | None:
    if os.environ.get("PLAYWRIGHT_CHROME") and Path(os.environ["PLAYWRIGHT_CHROME"]).is_file():
        return os.environ["PLAYWRIGHT_CHROME"]
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def find_ffmpeg_binary() -> str:
    candidates = [
        os.environ.get("FFMPEG"),
        shutil.which("ffmpeg"),
        str(ENGINE_DIR / "node_modules" / "ffmpeg-static" / "ffmpeg"),
        "/opt/homebrew/bin/ffmpeg",
        "/usr/local/bin/ffmpeg",
        "/Applications/Trae CN.app/Contents/Resources/app/bin/ffmpeg",
    ]
    for c in candidates:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return c
    raise RuntimeError("未找到可用的 ffmpeg，请先运行 bella_vibe.py doctor 安装引擎依赖或安装 ffmpeg")


def find_ffprobe_binary() -> str | None:
    candidates = [
        os.environ.get("FFPROBE"),
        shutil.which("ffprobe"),
        "/opt/homebrew/bin/ffprobe",
        "/usr/local/bin/ffprobe",
        "/Applications/Trae CN.app/Contents/Resources/app/bin/ffprobe",
        "/Applications/VideoFusion-macOS.app/Contents/Resources/ffprobe",
    ]
    for c in candidates:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            return c
    return None


def ensure_engine_runtime(seed_node_modules: str | None = None) -> dict[str, object]:
    """将内置 assets/lemo-opuscar 同步至运行时缓存目录，并确保 node_modules 可用。"""
    if not (VENDOR_DIR / "core" / "render" / "page.mjs").is_file():
        raise RuntimeError(f"内嵌 lemo-opuscar 不完整: {VENDOR_DIR}，请先运行 sync_upstream.py --sync")

    ENGINE_DIR.mkdir(parents=True, exist_ok=True)
    marker = ENGINE_DIR / ".bella-sync-meta"
    upstream_meta_file = VENDOR_DIR / "UPSTREAM.json"
    expected_sig = upstream_meta_file.read_text(encoding="utf-8").strip() if upstream_meta_file.is_file() else "v1"

    if not (ENGINE_DIR / "core" / "render" / "page.mjs").is_file() or (
        not marker.is_file() or marker.read_text(encoding="utf-8").strip() != expected_sig
    ):
        for item in VENDOR_DIR.iterdir():
            if item.name in {"node_modules", ".venv"}:
                continue
            dst = ENGINE_DIR / item.name
            if dst.exists():
                if dst.is_dir():
                    shutil.rmtree(dst)
                else:
                    dst.unlink()
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)
        marker.write_text(expected_sig, encoding="utf-8")

    nm_dir = ENGINE_DIR / "node_modules"
    required_pkgs = ["playwright-core", "three"]
    nm_ready = all((nm_dir / pkg / "package.json").is_file() for pkg in required_pkgs)

    if not nm_ready and seed_node_modules:
        seed_path = Path(seed_node_modules).expanduser().resolve()
        if all((seed_path / pkg / "package.json").is_file() for pkg in required_pkgs):
            if nm_dir.exists():
                shutil.rmtree(nm_dir)
            shutil.copytree(seed_path, nm_dir, symlinks=True)
            nm_ready = True

    if not nm_ready:
        npm_bin = shutil.which("npm")
        if npm_bin:
            subprocess.run(
                [npm_bin, "install", "--no-audit", "--no-fund", "--loglevel=error"],
                cwd=str(ENGINE_DIR),
                check=True,
            )
            nm_ready = all((nm_dir / pkg / "package.json").is_file() for pkg in required_pkgs)

    return {
        "engine_dir": str(ENGINE_DIR),
        "node_modules_ready": nm_ready,
    }


def inspect_png_alpha_zero_ratio(png_path: Path) -> float | None:
    """纯标准库快速抽样检查 RGBA PNG 中完全透明像素（Alpha == 0）占比，用于验证透明底无全屏底色。"""
    data = png_path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    pos = 8
    width = height = color_type = bit_depth = 0
    idat_chunks: list[bytes] = []
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"IDAT":
            idat_chunks.append(chunk)
        elif ctype == b"IEND":
            break
    if color_type != 6 or bit_depth != 8 or not idat_chunks:
        return None
    raw = zlib.decompress(b"".join(idat_chunks))
    stride = width * 4
    pos = 0
    prev_row = bytearray(stride)
    zero_alpha = 0
    sampled = 0
    step_y = max(1, height // 120)
    step_x = max(1, width // 120)
    cur_row = bytearray(stride)
    for y in range(height):
        ftype = raw[pos]
        pos += 1
        row = raw[pos : pos + stride]
        pos += stride
        if ftype == 0:
            cur_row[:] = row
        elif ftype == 1:
            for i in range(stride):
                left = cur_row[i - 4] if i >= 4 else 0
                cur_row[i] = (row[i] + left) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                cur_row[i] = (row[i] + prev_row[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = cur_row[i - 4] if i >= 4 else 0
                up = prev_row[i]
                cur_row[i] = (row[i] + ((left + up) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = cur_row[i - 4] if i >= 4 else 0
                b = prev_row[i]
                c = prev_row[i - 4] if i >= 4 else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur_row[i] = (row[i] + pr) & 0xFF
        prev_row[:] = cur_row
        if y % step_y == 0:
            for x in range(0, width, step_x):
                sampled += 1
                if cur_row[x * 4 + 3] == 0:
                    zero_alpha += 1
    return round(zero_alpha / max(1, sampled), 4)


def probe_video_file(video_path: Path) -> dict[str, object]:
    ffprobe = find_ffprobe_binary()
    if ffprobe:
        out = subprocess.check_output(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames,duration",
                "-show_entries",
                "format=duration,size",
                "-of",
                "json",
                str(video_path),
            ],
            text=True,
        )
        return json.loads(out)
    ffmpeg = find_ffmpeg_binary()
    proc = subprocess.run([ffmpeg, "-i", str(video_path)], capture_output=True, text=True, check=False)
    return {"raw_ffmpeg_probe": proc.stderr[-800:]}


def cmd_doctor(args: argparse.Namespace) -> int:
    rt = ensure_engine_runtime(seed_node_modules=args.seed_node_modules)
    node_cmd, node_env = find_node_runtime()
    chrome = find_chrome_binary()
    ffmpeg = find_ffmpeg_binary()
    ffprobe = find_ffprobe_binary()
    print(
        json.dumps(
            {
                "status": "ok" if rt["node_modules_ready"] else "needs_deps",
                **rt,
                "node": node_cmd[0],
                "electron_as_node": node_env.get("ELECTRON_RUN_AS_NODE") == "1",
                "chrome": chrome,
                "ffmpeg": ffmpeg,
                "ffprobe": ffprobe,
                "vendor_dir": str(VENDOR_DIR),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if rt["node_modules_ready"] else 1


def cmd_match(args: argparse.Namespace) -> int:
    catalog_path = VENDOR_DIR / "styleboard" / "catalog.json"
    films_path = VENDOR_DIR / "styleboard" / "films_repo.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    films_info = json.loads(films_path.read_text(encoding="utf-8")) if films_path.is_file() else {}
    films_base = films_info.get("base", "")
    films_map = films_info.get("films", {})

    text = args.script or ""
    aspect = args.aspect
    scored: list[tuple[float, dict[str, object]]] = []

    for entry in catalog:
        slug = entry["slug"]
        style_json_path = VENDOR_DIR / "styles" / slug / "style.json"
        needs: list[str] = []
        if style_json_path.is_file():
            try:
                needs = json.loads(style_json_path.read_text(encoding="utf-8")).get("needs", [])
            except Exception:
                needs = []
        # 剔除需要外部生图器的风格，保证全自动纯代码 4K 渲染 100% 确定性跑通
        if "image-generation" in needs:
            continue

        score = 1.0
        for kw in STYLE_AFFINITY.get(slug, []):
            if kw.lower() in text.lower():
                score += 2.5

        for u in entry.get("uses", []):
            if any(tok.lower() in text.lower() for tok in re.split(r"[\s/&,-]+", u) if len(tok) >= 3):
                score += 0.8

        # 竖屏 9:16 优先奖励卡片/排版/信息图类干净构图风格
        if aspect == "9:16" and slug in {"desktop-flythrough", "swiss-motion", "dark-keynote", "iso-infographic", "ipad-sketch", "dataviz"}:
            score += 1.5

        poster = VENDOR_DIR / "styles" / slug / "poster.jpg"
        demo_mp4 = f"{films_base}{slug}.mp4" if slug in films_map and films_base else GALLERY_URL
        scored.append(
            (
                score,
                {
                    "slug": slug,
                    "cn": entry.get("cn", slug),
                    "en": entry.get("en", slug),
                    "category": entry.get("cat", ""),
                    "summary_cn": entry.get("line_cn", ""),
                    "score": round(score, 2),
                    "style_md": str(VENDOR_DIR / "styles" / slug / "STYLE.md"),
                    "poster": str(poster) if poster.is_file() else None,
                    "demo_video_url": demo_mp4,
                    "gallery_url": GALLERY_URL,
                },
            )
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    top = [item[1] for item in scored[: max(1, args.top)]]
    print(
        json.dumps(
            {
                "aspect": aspect,
                "size_4k": resolve_size(aspect),
                "selected": top[0] if top else None,
                "candidates": top,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).expanduser().resolve()
    project_dir.mkdir(parents=True, exist_ok=True)
    size_4k = resolve_size(args.aspect)

    for src in STARTER_DIR.iterdir():
        dst = project_dir / src.name
        if not dst.exists():
            if src.is_dir():
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)

    spec = {
        "title": args.title or project_dir.name,
        "aspect": args.aspect,
        "size": size_4k,
        "duration": args.duration,
        "fps": args.fps,
        "transparent": bool(args.alpha),
        "style_slug": args.style or "desktop-flythrough",
    }
    (project_dir / "vibe.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "initialized", "project": str(project_dir), **spec}, ensure_ascii=False, indent=2))
    return 0


def run_node_renderer(extra_args: list[str], seed_node_modules: str | None = None) -> dict[str, object]:
    rt = ensure_engine_runtime(seed_node_modules=seed_node_modules)
    if not rt["node_modules_ready"]:
        raise RuntimeError("引擎缓存缺少 node_modules，请运行 bella_vibe.py doctor 安装依赖")
    node_cmd, env = find_node_runtime()
    chrome = find_chrome_binary()
    if chrome:
        env["PLAYWRIGHT_CHROME"] = chrome
    ffmpeg = find_ffmpeg_binary()

    cmd = [
        *node_cmd,
        str(RENDER_MJS),
        "--engine",
        str(ENGINE_DIR),
        "--ffmpeg",
        ffmpeg,
        *extra_args,
    ]
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"渲染进程失败 (exit {proc.returncode}):\n{proc.stderr}\n{proc.stdout}")
    last_line = [ln for ln in proc.stdout.splitlines() if ln.strip().startswith("{")][-1]
    return json.loads(last_line)


def cmd_stills(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).expanduser().resolve()
    size_4k = resolve_size(args.size)
    extra = [
        "--demo",
        str(project_dir),
        "--size",
        size_4k,
        "--stills",
        args.times,
    ]
    if args.out_dir:
        extra.extend(["--still-dir", str(Path(args.out_dir).expanduser().resolve())])
    if args.alpha:
        extra.append("--alpha")
    if args.query:
        extra.extend(["--q", args.query])

    res = run_node_renderer(extra, seed_node_modules=args.seed_node_modules)
    if args.alpha:
        alpha_stats = {}
        for fpath in res.get("files", []):
            p = Path(fpath)
            alpha_stats[p.name] = inspect_png_alpha_zero_ratio(p)
        res["alpha_zero_ratio"] = alpha_stats
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    project_dir = Path(args.project).expanduser().resolve()
    size_4k = resolve_size(args.size)
    out_file = Path(args.out).expanduser().resolve() if args.out else (
        project_dir / "out" / ("video.mov" if args.alpha else "video.mp4")
    )
    extra = [
        "--demo",
        str(project_dir),
        "--size",
        size_4k,
        "--fps",
        str(args.fps),
        "--workers",
        str(args.workers),
        "--out",
        str(out_file),
    ]
    if args.alpha:
        extra.append("--alpha")
    if args.query:
        extra.extend(["--q", args.query])

    res = run_node_renderer(extra, seed_node_modules=args.seed_node_modules)
    probe = probe_video_file(out_file)
    res["probe"] = probe
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="bella-vibe-video 4K 视频素材引擎")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="检查并准备 4K 渲染运行时")
    p_doc.add_argument("--seed-node-modules", default=None, help="可选：复用已有 node_modules 目录初始化缓存")
    p_doc.set_defaults(func=cmd_doctor)

    p_match = sub.add_parser("match", help="根据口播文案与画幅智能推荐视觉风格及现有 Demo")
    p_match.add_argument("--script", required=True, help="口播文案内容")
    p_match.add_argument("--aspect", default="16:9", help="目标画幅，如 16:9 或 9:16")
    p_match.add_argument("--top", type=int, default=3, help="返回候选风格数量")
    p_match.set_defaults(func=cmd_match)

    p_init = sub.add_parser("init", help="初始化 4K 响应式 B-roll 工程目录")
    p_init.add_argument("--project", required=True, help="目标工程目录")
    p_init.add_argument("--title", default="", help="片段标题")
    p_init.add_argument("--aspect", default="16:9", help="画幅比例，如 16:9、9:16、1:1")
    p_init.add_argument("--duration", type=float, default=6.0, help="片段时长（秒）")
    p_init.add_argument("--fps", type=int, default=30, help="帧率（默认 30）")
    p_init.add_argument("--style", default="desktop-flythrough", help="选定风格 slug")
    p_init.add_argument("--alpha", action="store_true", help="启用透明底 Alpha 模式（用于叠加真人出镜）")
    p_init.set_defaults(func=cmd_init)

    p_stills = sub.add_parser("stills", help="在 4K 视口下抽取关键静帧 PNG（支持透明底统计）")
    p_stills.add_argument("--project", required=True, help="工程目录")
    p_stills.add_argument("--size", default="9:16", help="画幅或 WxH 分辨率")
    p_stills.add_argument("--times", default="0.5,2.5,4.5", help="逗号分隔的抽帧秒数")
    p_stills.add_argument("--out-dir", default="", help="静帧输出目录")
    p_stills.add_argument("--alpha", action="store_true", help="透明底 PNG 捕获")
    p_stills.add_argument("--query", default="", help="传递给页面 URL 的查询参数（如 scene=01）")
    p_stills.add_argument("--seed-node-modules", default=None)
    p_stills.set_defaults(func=cmd_stills)

    p_render = sub.add_parser("render", help="渲染 4K .mp4（全屏）或 4K ProRes 4444 .mov（透明底）")
    p_render.add_argument("--project", required=True, help="工程目录")
    p_render.add_argument("--size", default="9:16", help="画幅或 WxH 分辨率")
    p_render.add_argument("--fps", type=int, default=30, help="输出帧率")
    p_render.add_argument("--workers", type=int, default=3, help="并发浏览器数")
    p_render.add_argument("--out", default="", help="输出文件路径")
    p_render.add_argument("--alpha", action="store_true", help="输出带 Alpha 通道的 4K ProRes 4444 .mov")
    p_render.add_argument("--query", default="", help="传递给页面 URL 的查询参数（如 scene=01）")
    p_render.add_argument("--seed-node-modules", default=None)
    p_render.set_defaults(func=cmd_render)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
