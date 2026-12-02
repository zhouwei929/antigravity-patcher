# -*- coding: utf-8 -*-
r"""
fetch-source.py -- 拉取上游补丁源码到 .\source
==============================================

repatch.py 依赖上游 Open AG Patcher 的 patcher 包，
但上游源码不随本仓库分发（GPL-3.0 项目，直接引用上游更干净）。

用法：
    python fetch-source.py
    python fetch-source.py --proxy http://127.0.0.1:7897     # 走本地代理
    python fetch-source.py --repo AvenCores/open-antigravity-patcher
    python fetch-source.py --tag v1.0.0                      # 指定 tag / 分支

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

# 上游多个候选，按顺序尝试（原仓库时有时无，用镜像兜底）
MIRRORS = [
    "trustybird/AvenCores-open-antigravity-patcher",
    "AvenCores/open-antigravity-patcher",
]


def build_opener(proxy):
    if proxy:
        handlers = [urllib.request.ProxyHandler({"http": proxy, "https": proxy})]
    else:
        # 空 handler = 走系统代理设置；Clash / v2ray 开着就能直接用
        handlers = [urllib.request.ProxyHandler()]
    return urllib.request.build_opener(*handlers)


def get_default_branch(opener, repo):
    req = urllib.request.Request(
        "https://api.github.com/repos/" + repo,
        headers={"User-Agent": "ag-patch-fetch"},
    )
    with opener.open(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8")).get("default_branch", "main")


def download_zip(opener, repo, ref):
    url = "https://codeload.github.com/%s/zip/refs/heads/%s" % (repo, ref)
    req = urllib.request.Request(url, headers={"User-Agent": "ag-patch-fetch"})
    with opener.open(req, timeout=180) as r:
        return r.read()


def extract_source(blob, dest):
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
            return False

        if os.path.isdir(dest):
            shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(root, dest)
        return True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proxy", default=os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY"),
                    help="例如 http://127.0.0.1:7897")
    ap.add_argument("--repo", default=None, help="指定上游仓库 owner/name，默认按内置镜像顺序尝试")
    ap.add_argument("--tag", default=None, help="指定 tag / 分支，默认用上游默认分支")
    ap.add_argument("--dest", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "source"))
    args = ap.parse_args()

    opener = build_opener(args.proxy)
    repos = [args.repo] if args.repo else MIRRORS

    for repo in repos:
        ref = args.tag
        if not ref:
            try:
                ref = get_default_branch(opener, repo)
            except Exception as e:
                print("[!] %s 查询分支失败（%r），按 main 试" % (repo, e))
                ref = "main"

        print("[*] 尝试：%s @ %s" % (repo, ref))
        try:
            blob = download_zip(opener, repo, ref)
        except Exception as e:
            print("[!] 下载失败：%r" % e)
            continue

        print("[i] 已下载 %.1f KB" % (len(blob) / 1024.0))
        if not extract_source(blob, args.dest):
            print("[!] 压缩包里没有 source 目录，换下一个源")
            continue

        n = sum(len(f) for _, _, f in os.walk(args.dest))
        print("[OK] 源码已就绪：%s （%d 个文件）" % (args.dest, n))
        print("     来源：https://github.com/%s" % repo)
        print("     接下来双击 patch.bat 即可。")
        return 0

    print("[x] 所有源都失败了。")
    print("    网络不通时请加 --proxy，例如：")
    print(r"    python fetch-source.py --proxy http://127.0.0.1:7897")
    print("    也可以从上游仓库网页手动下载 zip，把里面的 source 目录拷到本目录。")
    return 2


if __name__ == "__main__":
    sys.exit(main())
