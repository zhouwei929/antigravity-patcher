# -*- coding: utf-8 -*-
"""
fetch-source.py —— 拉取上游补丁源码到 .\source
==============================================

repatch.py 依赖上游 AvenCores/open-antigravity-patcher 的 patcher 包，
但上游源码不随本仓库分发（GPL-3.0 项目，直接引用上游更干净）。

用法：
    python fetch-source.py
    python fetch-source.py --proxy http://127.0.0.1:7897     # 走本地代理
    python fetch-source.py --tag v1.0.0                      # 指定 tag

完成后目录结构：
    .\source\patcher\...
"""

import argparse
import io
import json
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile

REPO = "AvenCores/open-antigravity-patcher"
API = "https://api.github.com/repos/" + REPO
CODELOAD = "https://codeload.github.com/" + REPO + "/zip/refs/heads/"


def build_opener(proxy):
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
    else:
        # 默认走系统代理设置；Clash / v2ray 之类开着就能直接用
        handlers.append(urllib.request.ProxyHandler())
    return urllib.request.build_opener(*handlers)


def get_default_branch(opener):
    req = urllib.request.Request(API, headers={"User-Agent": "ag-patch-fetch"})
    with opener.open(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8")).get("default_branch", "main")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy", default=os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY"),
                    help="例如 http://127.0.0.1:7897")
    ap.add_argument("--tag", default=None, help="指定 tag / 分支，默认用上游默认分支")
    ap.add_argument("--dest", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "source"))
    args = ap.parse_args()

    opener = build_opener(args.proxy)
    ref = args.tag
    if not ref:
        try:
            ref = get_default_branch(opener)
        except Exception as e:
            print("[!] 无法访问 GitHub API（%r），回退到 main 分支重试" % e)
            ref = "main"

    url = CODELOAD + ref
    print("[*] 下载：%s" % url)

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ag-patch-fetch"})
        with opener.open(req, timeout=120) as r:
            blob = r.read()
    except Exception as e:
        print("[x] 下载失败：%r" % e)
        print("    网络不通时请加 --proxy，例如：")
        print(r"    python fetch-source.py --proxy http://127.0.0.1:7897")
        return 2

    print("[i] 已下载 %.1f KB" % (len(blob) / 1024.0))

    tmp = tempfile.mkdtemp(prefix="agpatch_")
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            zf.extractall(tmp)

        root = None
        for name in os.listdir(tmp):
            p = os.path.join(tmp, name)
            if os.path.isdir(p) and os.path.isdir(os.path.join(p, "source")):
                root = os.path.join(p, "source")
                break
        if root is None:
            print("[x] 压缩包里没找到 source 目录，上游结构可能变了")
            return 3

        if os.path.isdir(args.dest):
            shutil.rmtree(args.dest, ignore_errors=True)
        shutil.copytree(root, args.dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    n = sum(len(f) for _, _, f in os.walk(args.dest))
    print("[√] 源码已就绪：%s （%d 个文件）" % (args.dest, n))
    print("    接下来双击 patch.bat 即可。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
