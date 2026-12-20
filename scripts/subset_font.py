#!/usr/bin/env python3
"""Subset LXGW WenKai Regular to the exact character set used by the site."""

from __future__ import annotations

import json
import os
import shutil
import socket
import string
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache"
RAW_FONT_PATH = CACHE_DIR / "LXGWWenKai-Regular.ttf"
OUTPUT_FONT_PATH = ROOT / "fonts" / "wenkai-subset.woff2"
WIN_FONTS_DIR = Path(r"C:\Windows\Fonts")

TIMEOUT_SEC = 20
MIN_FONT_BYTES = 2 * 1024 * 1024
TTF_HEADERS = (b"\x00\x01\x00\x00", b"OTTO", b"true", b"ttcf")

FONT_URLS = [
    "https://github.com/lxgw/LxgwWenKai/releases/latest/download/LXGWWenKai-Regular.ttf",
    "https://github.com/lxgw/LxgwWenKai/releases/download/v1.511/LXGWWenKai-Regular.ttf",
    "https://github.com/lxgw/LxgwWenKai/releases/download/v1.501/LXGWWenKai-Regular.ttf",
    "https://ghfast.top/https://github.com/lxgw/LxgwWenKai/releases/latest/download/LXGWWenKai-Regular.ttf",
    "https://gh-proxy.com/https://github.com/lxgw/LxgwWenKai/releases/latest/download/LXGWWenKai-Regular.ttf",
    "https://cdn.jsdelivr.net/gh/lxgw/LxgwWenKai@main/fonts/TTF/LXGWWenKai-Regular.ttf",
    "https://fastly.jsdelivr.net/gh/lxgw/LxgwWenKai@main/fonts/TTF/LXGWWenKai-Regular.ttf",
]

COMMON_PUNCT = (
    "，。？！；：、·—…“”‘’「」『』（）()《》〈〉【】"
    "　·•-—_+=.,:;?!'\"/\\|[]{}~`@#$%^&*<>0123456789"
)


def detect_proxy() -> dict[str, str]:
    proxies = urllib.request.getproxies()
    if proxies.get("https") or proxies.get("http"):
        return {k: v for k, v in proxies.items() if k in ("http", "https")}

    for port in (7897, 7890, 10808, 10809):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.6):
                url = f"http://127.0.0.1:{port}"
                return {"http": url, "https": url}
        except OSError:
            continue
    return {}


def build_opener(proxies: dict[str, str]) -> urllib.request.OpenerDirector:
    handlers = []
    if proxies:
        handlers.append(urllib.request.ProxyHandler(proxies))
    else:
        handlers.append(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener(*handlers)


def is_valid_ttf(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < MIN_FONT_BYTES:
        return False
    with path.open("rb") as f:
        header = f.read(4)
    return header in TTF_HEADERS


def ensure_deps() -> None:
    missing = []
    for pkg in ("fontTools", "brotli"):
        try:
            __import__(pkg)
        except ImportError:
            missing.append("fonttools" if pkg == "fontTools" else pkg)
    if missing:
        print(f"[INFO] Installing missing packages: {missing}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", *missing])


def collect_chars() -> set[str]:
    chars: set[str] = set()
    chars.update(string.ascii_letters)
    chars.update(string.digits)
    chars.update(COMMON_PUNCT)

    for rel in ("index.html", "app.js", "style.css"):
        path = ROOT / rel
        if path.exists():
            chars.update(path.read_text(encoding="utf-8"))

    works_path = ROOT / "data" / "works.json"
    if works_path.exists():
        data = json.loads(works_path.read_text(encoding="utf-8"))
        chars.update(json.dumps(data, ensure_ascii=False))

    return {ch for ch in chars if ord(ch) >= 0x20 and ch != "\u3000"}


def check_windows_fonts() -> Path | None:
    if not WIN_FONTS_DIR.exists():
        return None
    for name in ("LXGWWenKai-Regular.ttf", "LXGWWenKaiLite-Regular.ttf"):
        candidate = WIN_FONTS_DIR / name
        if is_valid_ttf(candidate):
            return candidate
    return None


def download_from_api(opener: urllib.request.OpenerDirector) -> list[str]:
    api_url = "https://api.github.com/repos/lxgw/LxgwWenKai/releases/latest"
    urls: list[str] = []
    try:
        req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"})
        with opener.open(req, timeout=TIMEOUT_SEC) as resp:
            info = json.loads(resp.read().decode("utf-8"))
        for asset in info.get("assets", []):
            if asset.get("name") == "LXGWWenKai-Regular.ttf" and asset.get("browser_download_url"):
                urls.append(asset["browser_download_url"])
    except Exception as exc:
        print(f"[INFO] GitHub API lookup skipped: {exc}")
    return urls


def download_font() -> tuple[bool, str]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if is_valid_ttf(RAW_FONT_PATH):
        return True, f"cache:{RAW_FONT_PATH}"

    win_font = check_windows_fonts()
    if win_font:
        shutil.copy2(win_font, RAW_FONT_PATH)
        return True, f"windows_fonts:{win_font}"

    proxies = detect_proxy()
    print(f"[INFO] Detected proxy: {proxies or 'none (direct)'}")
    opener = build_opener(proxies)

    candidates = download_from_api(opener) + FONT_URLS
    seen = set()
    ordered_urls = []
    for u in candidates:
        if u not in seen:
            seen.add(u)
            ordered_urls.append(u)

    tmp_path = CACHE_DIR / "LXGWWenKai-Regular.ttf.part"
    for url in ordered_urls:
        print(f"[INFO] Trying: {url}")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with opener.open(req, timeout=TIMEOUT_SEC) as resp:
                data = resp.read()
            tmp_path.write_bytes(data)
            if is_valid_ttf(tmp_path):
                if RAW_FONT_PATH.exists():
                    RAW_FONT_PATH.unlink()
                tmp_path.replace(RAW_FONT_PATH)
                size_mb = RAW_FONT_PATH.stat().st_size / 1024 / 1024
                print(f"[OK] Downloaded valid TTF ({size_mb:.2f} MB) from {url}")
                return True, url
            print(f"[WARN] Downloaded file invalid or too small ({len(data)} bytes) from {url}")
            tmp_path.unlink(missing_ok=True)
        except Exception as exc:
            print(f"[WARN] Failed {url}: {exc}")
            tmp_path.unlink(missing_ok=True)

    return False, ""


def main() -> int:
    ensure_deps()
    from fontTools import subset
    from fontTools.ttLib import TTFont

    chars = collect_chars()
    print(f"[INFO] Collected {len(chars)} unique characters from project files.")

    ok, source = download_font()
    if not ok:
        print("[ERROR] All font download sources failed.")
        return 1

    font = TTFont(str(RAW_FONT_PATH))
    cmap = font.getBestCmap() or {}
    missing = sorted(ch for ch in chars if ord(ch) not in cmap)
    covered = len(chars) - len(missing)

    OUTPUT_FONT_PATH.parent.mkdir(parents=True, exist_ok=True)
    text_str = "".join(sorted(chars))

    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["kern", "liga", "calt", "ccmp", "locl", "vert", "vrt2"]
    options.desubroutinize = True

    subsetter = subset.Subsetter(options=options)
    subsetter.populate(text=text_str)
    subsetter.subset(font)
    font.save(str(OUTPUT_FONT_PATH))

    raw_mb = RAW_FONT_PATH.stat().st_size / 1024 / 1024
    out_kb = OUTPUT_FONT_PATH.stat().st_size / 1024
    print(f"[OK] Font source        : {source}")
    print(f"[OK] Original font size : {raw_mb:.2f} MB")
    print(f"[OK] Subset woff2 size  : {out_kb:.1f} KB ({OUTPUT_FONT_PATH})")
    print(f"[OK] Character coverage : {covered}/{len(chars)} unique chars")
    if missing:
        print(f"[WARN] Missing glyphs ({len(missing)}): {''.join(missing)}")
    else:
        print("[OK] Zero missing glyphs!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
