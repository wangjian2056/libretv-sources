#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 LibreTV 的 sources.json（仓库版 + gist 版）合并去重，
转换为 TVBox / 影视仓 / OK影视 订阅格式（JSON + XML）。

用法：
    python3 generate_tvbox.py \
        --repo https://raw.githubusercontent.com/wangjian2056/libretv-sources/main/sources.json \
        --gist https://gist.githubusercontent.com/wangjian2056/a0c1c6210e374012fb4bdde51e096b00/raw/LibreTV-SourceList.json \
        --out ./out

不做任何内容分发：仅做 URL 归一、去重与格式转换，不内置源、不改写源内容。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from xml.sax.saxutils import escape

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
MEDIA_RE = re.compile(r"\.(m3u8|mp4|flv|mkv|ts)(\?|$)", re.I)
HOT_WORDS = ("庆余年", "狂飙", "流浪地球", "斗罗大陆", "琅琊榜", "繁花", "我的阿勒泰")

# fnmedia-ext 的分类器会按名称跳过直播/电台/网盘源
NAME_BLOCKLIST = re.compile(r"(直播|电台|广播|iptv|卫视|央视|体育直播)", re.I)

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


# ---------- 抓取 ----------

def http_get(url: str, params: dict | None = None, timeout: int = 15,
             ua: str = UA, retries: int = 2) -> tuple[int, str]:
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    last = ""
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                return r.status, r.read(2_000_000).decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (403, 404, 429, 502, 503):
                break
        except Exception as e:
            last = f"{type(e).__name__}: {str(e)[:80]}"
    return 0, last


def load_json_url(url: str) -> dict:
    st, body = http_get(url, timeout=20)
    if st != 200:
        raise RuntimeError(f"拉取失败 {url} -> {body}")
    return json.loads(body)


def load_all(urls: list[str]) -> tuple[list[dict], list[dict]]:
    vods: list[dict] = []
    lives: list[dict] = []
    for u in urls:
        try:
            d = load_json_url(u)
        except Exception as e:
            print(f"  ! 跳过 {u}: {e}", file=sys.stderr)
            continue
        if isinstance(d, list):
            d = {"sources": d}
        vods += [x for x in (d.get("sources") or []) if isinstance(x, dict)]
        lives += [x for x in (d.get("liveSources") or []) if isinstance(x, dict)]
    return vods, lives


# ---------- 归一 ----------

def domain_of(url: str) -> str:
    p = urllib.parse.urlsplit(url)
    return (p.netloc or "").lower().removeprefix("www.")


def candidates_for(url: str) -> list[str]:
    """同一站点的候选接口：优先 /from/*m3u8（直链），其次 /provide/vod。"""
    url = (url or "").strip()
    if not url:
        return []
    base = url.split("/provide/vod")[0].rstrip("/")
    out: list[str] = []
    m = re.search(r"/provide/vod/(from/\w+)$", url, re.I)
    if m:
        # from/*m3u8 变体：直接给 m3u8 直链，TVBox 端播放最稳
        out.append(base + "/provide/vod/" + m.group(1))
    if "/provide/vod" in url:
        # 显式写 at/json：插件 classify_site 会原样保留，不会再改写
        out.append(base + "/provide/vod/at/json")
    else:
        out.append(url)
    seen, uniq = set(), []
    for c in out:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return uniq


def key_for(name: str, api: str, used: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "", domain_of(api).encode("idna").decode("ascii"))[:14]
    slug = re.sub(r"[^a-z0-9]+", "", name.lower())[:8]
    k = (base or slug or "src")
    if slug and slug not in base:
        k = f"{k}_{slug}"[:20]
    n = 2
    orig = k
    while k in used:
        k = f"{orig}{n}"
        n += 1
    used.add(k)
    return k


# ---------- 探测 ----------

def probe(api: str) -> dict:
    """按 fnmedia-ext 的方式探测：GET api?ac=detail&wd=<热词>。"""
    for wd in HOT_WORDS:
        st, body = http_get(api, {"ac": "detail", "wd": wd}, timeout=12)
        if st != 200:
            continue
        try:
            j = json.loads(body)
        except Exception:
            continue
        if not isinstance(j, dict) or j.get("code") not in (1, "1"):
            continue
        lst = j.get("list") or []
        if not lst:
            continue
        direct = sum(1 for v in lst if MEDIA_RE.search(v.get("vod_play_url", "") or ""))
        return {"ok": True, "count": len(lst), "direct": direct, "word": wd}
    return {"ok": False}


# ---------- 输出 ----------

def build_sites(vods: list[dict]) -> tuple[list[dict], list[dict]]:
    """按域名合并；返回 (可用站点, 不可用记录)。"""
    groups: dict[str, dict] = {}
    for s in vods:
        name = str(s.get("name") or "").strip()
        raw = str(s.get("url") or "").strip()
        if not raw:
            continue
        if NAME_BLOCKLIST.search(name):
            continue
        d = domain_of(raw)
        if not d:
            continue
        g = groups.setdefault(d, {"names": [], "cands": []})
        if name and name not in g["names"]:
            g["names"].append(name)
        for c in candidates_for(raw):
            if c not in g["cands"]:
                g["cands"].append(c)

    def one(item):
        d, g = item
        for c in g["cands"]:
            r = probe(c)
            if r["ok"]:
                return d, g, c, r
        return d, g, None, {"ok": False}

    sites, dead = [], []
    used: set[str] = set()
    with ThreadPoolExecutor(max_workers=8) as ex:
        for d, g, api, r in ex.map(one, list(groups.items())):
            name = g["names"][0] if g["names"] else d
            if not api:
                dead.append({"name": name, "domain": d})
                continue
            sites.append({
                "key": key_for(name, api, used),
                "name": name,
                "type": 1,
                "api": api,
                "ext": "",
                "searchable": 1,
                "quickSearch": 1,
                "filterable": 1,
                "playerType": 1,
            })
            sites[-1]["_probe"] = r
    return sites, dead


def build_lives(lives: list[dict]) -> list[dict]:
    out, seen = [], set()
    for l in lives:
        name = str(l.get("name") or "").strip()
        url = str(l.get("url") or "").strip()
        if not url or url in seen:
            continue
        seen.add(url)
        out.append({
            "name": name or domain_of(url),
            "type": 0,
            "url": url,
            "playerType": 1,
            "ua": "okhttp/3.15",
            "epg": "",
        })
    return out


FLAGS = ["youku", "qq", "iqiyi", "qiyi", "letv", "sohu", "tudou",
         "pptv", "mgtv", "wasu", "bilibili", "renrenmi"]


def to_xml(cfg: dict) -> str:
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<TVBox>"]
    lines.append(f'  <title>{escape(cfg["name"])}</title>')
    lines.append("  <sites>")
    for s in cfg["sites"]:
        attrs = {
            "key": s["key"], "name": s["name"], "type": s["type"],
            "api": s["api"], "searchable": s.get("searchable", 1),
            "quickSearch": s.get("quickSearch", 1),
            "filterable": s.get("filterable", 1),
        }
        a = " ".join(f'{k}="{escape(str(v), {chr(34): "&quot;"})}"' for k, v in attrs.items())
        lines.append(f"    <site {a} />")
    lines.append("  </sites>")
    lines.append("  <parses />")
    lines.append("  <flags>" + ",".join(FLAGS) + "</flags>")
    lines.append("</TVBox>")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--gist", required=True)
    ap.add_argument("--out", default="./out")
    ap.add_argument("--name", default="LibreTV 合并源（TVBox / 影视仓 / OK影视）")
    ap.add_argument("--no-probe", action="store_true", help="跳过可用性探测")
    args = ap.parse_args()

    print("拉取源清单 ...")
    vods, lives = load_all([args.repo, args.gist])
    print(f"  原始点播 {len(vods)} 条，直播 {len(lives)} 条")

    if args.no_probe:
        groups = {}
        for s in vods:
            name = str(s.get("name") or "").strip()
            raw = str(s.get("url") or "").strip()
            if not raw or NAME_BLOCKLIST.search(name):
                continue
            d = domain_of(raw)
            g = groups.setdefault(d, {"names": [], "cands": []})
            if name and name not in g["names"]:
                g["names"].append(name)
            for c in candidates_for(raw):
                if c not in g["cands"]:
                    g["cands"].append(c)
        used, sites, dead = set(), [], []
        for d, g in groups.items():
            sites.append({"key": key_for(g["names"][0] if g["names"] else d, g["cands"][0], used),
                          "name": g["names"][0] if g["names"] else d, "type": 1,
                          "api": g["cands"][0], "ext": "", "searchable": 1,
                          "quickSearch": 1, "filterable": 1, "playerType": 1})
    else:
        print("探测接口可用性 ...")
        sites, dead = build_sites(vods)

    for s in sites:
        r = s.pop("_probe", None)
        if r:
            print(f"  ✅ {s['name']:12} {r['count']:>3} 条 / 直链 {r['direct']:>3}  (词:{r['word']})")
    for d in dead:
        print(f"  ❌ {d['name']:12} 搜索无结果，已跳过")
    print(f"  合计可用 {len(sites)} 个站点，跳过 {len(dead)} 个")

    cfg = {
        "name": args.name,
        "spider": "",
        "sites": sites,
        "lives": build_lives(lives),
        "parses": [],
        "flags": FLAGS,
    }

    os.makedirs(args.out, exist_ok=True)
    p_json = os.path.join(args.out, "tvbox.json")
    p_xml = os.path.join(args.out, "tvbox.xml")
    p_merge = os.path.join(args.out, "sources-merged.json")

    with open(p_json, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    with open(p_xml, "w", encoding="utf-8") as f:
        f.write(to_xml(cfg))
    with open(p_merge, "w", encoding="utf-8") as f:
        json.dump({
            "name": args.name,
            "version": 2,
            "sources": [{"name": s["name"], "url": s["api"]} for s in sites],
            "liveSources": cfg["lives"],
        }, f, ensure_ascii=False, indent=2)

    for p in (p_json, p_xml, p_merge):
        print(f"  → {p}  ({os.path.getsize(p)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
