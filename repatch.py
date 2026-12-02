# -*- coding: utf-8 -*-
"""
Antigravity 2.0 补丁 —— 升级后一键重打
=======================================

为什么需要它
-----------
Antigravity 每次自动升级，安装包会把下面的文件整个替换掉：
    C:\\Users\\Administrator\\AppData\\Local\\Programs\\antigravity\\resources\\bin\\language_server.exe
补丁写在那个文件里面，文件一被替换，补丁就没了。
表现出来的现象是：登录时报 "this account is not eligible to use Antigravity"，
                      或者 "not currently available in your location"。
这时候不需要重装、不需要改设置，双击桌面上的
    「Antigravity补丁-升级后双击重打.bat」
重打一次就恢复了。

它到底改了什么
-------------
只改 5 个字节，把 x64 汇编里这句
    cmp byte ptr [rax+8], 0 ; je  xxxx        （读 hasValidAuth，为 0 就跳走）
换成
    mov byte ptr [rax+8], 1 ; nop ; nop       （直接当成已授权）
文件总大小前后完全一致，不增不减，不做重打包。
改之前自动备份为 language_server.exe.agybak（同目录）。

怎么还原
-------
把 language_server.exe 删掉，把 language_server.exe.agybak 改名回
language_server.exe 即可，一步到位。

依赖
----
Python 3 + packaging。脚本里已经指定了带 packaging 的解释器路径；
若报缺少 packaging，执行：
    "C:\\Users\\Administrator\\.workbuddy\\binaries\\python\\envs\\default\\Scripts\\python.exe" -m pip install packaging

作者备注：脚本本体由 WorkBuddy 生成，补丁算法来自 AvenCores 的 Open AG Patcher（GPL-3.0）。
"""

import os
import sys
import time
import subprocess

# ---- 路径：源码运行时用同目录 source/，打包成 exe 后 patcher 已内嵌 ----
FROZEN = bool(getattr(sys, "frozen", False))
if FROZEN:
    BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
    SOURCE_DIR = os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "source")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    SOURCE_DIR = os.path.join(BASE_DIR, "source")
BAK_EXT = ".agybak"


def say(msg=""):
    print(msg, flush=True)


def banner():
    say("=" * 62)
    say("  Antigravity 补丁重打工具")
    say("  用途：Antigravity 自动升级后，恢复被覆盖的区域限制补丁")
    say("=" * 62)
    say()


def kill_antigravity():
    """打补丁前必须让 Antigravity 退出，否则文件被占用写不进去。"""
    say("[*] 正在关闭 Antigravity ...")
    for name in ("Antigravity.exe", "language_server.exe"):
        try:
            subprocess.run(["taskkill", "/IM", name, "/F"],
                           capture_output=True, timeout=20)
        except Exception:
            pass
    time.sleep(2)
    left = subprocess.run(["tasklist"], capture_output=True, timeout=30)
    out = (left.stdout or b"").decode("mbcs", "replace").lower()
    if "antigravity.exe" in out or "language_server.exe" in out:
        say("[!] 还有进程没关掉，可能文件仍被占用。")
        say("    请手动退出 Antigravity（右下角托盘图标也右键退出），再重新双击本脚本。")
        return False
    say("[√] 已关闭")
    return True


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    banner()

    # ---------- 0. 检查源码目录 ----------
    if not FROZEN and not os.path.isdir(SOURCE_DIR):
        say("[×] 找不到补丁源码目录：")
        say("    " + SOURCE_DIR)
        say("    先跑一次：python fetch-source.py")
        say("    或从上游仓库下载 source 目录放到本脚本旁边。")
        return 2
    if not FROZEN:
        sys.path.insert(0, SOURCE_DIR)

    # ---------- 1. 加载补丁模块 ----------
    try:
        from packaging.version import Version
        from patcher.constants import MIN_ANTIGRAVITY_VERSION
        from patcher.manager.discovery import (
            find_manager_binary,
            get_antigravity_version,
        )
        from patcher.manager.patcher import (
            get_status,
            is_locked,
            do_patch_manager,
            MANAGER_GATE,
        )
    except ModuleNotFoundError as e:
        say("[×] 缺少依赖：" + str(e))
        say("    请执行下面这条命令补上 packaging：")
        say(r'    "C:\Users\Administrator\.workbuddy\binaries\python\envs\default\Scripts\python.exe" -m pip install packaging')
        return 2
    except Exception as e:
        say("[×] 模块加载失败：" + repr(e))
        return 2

    # ---------- 2. 定位目标文件 ----------
    path = find_manager_binary()
    if not path or not os.path.isfile(path):
        say("[×] 没找到 language_server.exe")
        say("    说明 Antigravity 没装、或者装在了非默认位置。")
        say("    可以先打开一次 Antigravity 确认能正常启动，再重跑本脚本。")
        return 3

    say("[i] 目标文件：" + path)
    say("[i] 文件大小：" + f"{os.path.getsize(path):,} 字节")

    ver = get_antigravity_version(path)
    say("[i] 应用版本：" + str(ver))

    # ---------- 3. 版本下限检查 ----------
    try:
        if Version(str(ver)) < Version(MIN_ANTIGRAVITY_VERSION):
            say("[!] 版本 %s 低于补丁支持的最低版本 %s" % (ver, MIN_ANTIGRAVITY_VERSION))
            say("    补丁特征很可能对不上，请先升级 Antigravity。")
            return 4
    except Exception:
        say("[!] 版本号识别失败，继续尝试（若签名对不上会明确提示）。")
    say()

    # ---------- 4. 当前是否已打 ----------
    status = get_status(path)[0]
    if status == "patched":
        say("[√] 当前已经是补丁状态，不需要重打。")
        say("    如果仍然进不去，那是账号地区或配额的问题，不是补丁能解决的。")
        say("    常见表现：Not Eligible / 403 / 配额用完 / HTTP 500。")
        return 0

    # ---------- 5. 预检签名，避免走到交互式提问 ----------
    say("[*] 检查补丁特征 ...")
    try:
        with open(path, "rb") as f:
            data = f.read()
        kind, off, gate = MANAGER_GATE.resolve(data)
        say("[√] 特征唯一命中：%s @ 0x%x" % (gate.desc, off))
        del data
    except LookupError as e:
        say("[×] 这个版本的二进制里找不到补丁特征：" + str(e))
        say("    说明 Antigravity 又改了内部结构，当前版本的补丁算法不适用了。")
        say("    这种情况只能等补丁项目更新，别硬改，容易把程序改坏。")
        return 5
    except Exception as e:
        say("[×] 读取二进制失败：" + repr(e))
        return 5
    say()

    # ---------- 6. 关进程 ----------
    if not kill_antigravity():
        return 6
    say()

    if is_locked(path):
        say("[×] 文件仍被占用，无法写入。")
        say("    请彻底退出 Antigravity（含托盘图标）后重试。")
        return 6

    # ---------- 7. 打补丁 ----------
    say("[*] 开始打补丁（会自动生成备份，大文件需要十几秒，请勿关窗口）...")
    say()
    try:
        do_patch_manager(path)
    except Exception as e:
        say()
        say("[×] 打补丁过程出错：" + repr(e))
        return 7

    # ---------- 8. 结果校验 ----------
    say()
    after = get_status(path)[0]
    if after != "patched":
        say("[×] 补丁没有生效，当前状态：" + str(after))
        say("    备份还在，程序不会被改坏，可以再试一次。")
        return 7

    # 逐字节对比备份，确认只动了 5 个字节
    bak = path + BAK_EXT
    changed = None
    if os.path.isfile(bak):
        try:
            fa, fb = open(path, "rb"), open(bak, "rb")
            off = 0
            changed = 0
            while True:
                a = fa.read(1 << 20)
                b = fb.read(1 << 20)
                if not a and not b:
                    break
                if a != b:
                    changed += sum(1 for x, y in zip(a, b) if x != y)
                off += len(a)
            fa.close()
            fb.close()
        except Exception:
            changed = None

    say("=" * 62)
    say("  [√] 补丁成功，现在可以启动 Antigravity 了")
    say("=" * 62)
    if changed is not None:
        say("  改动字节数：" + str(changed) + " （正常应为 5）")
    if os.path.isfile(bak):
        say("  备份文件  ：" + bak)
        say("  还原方法  ：删掉 language_server.exe，把备份改名回原名")
    say()
    say("  提示：Antigravity 下次升级后补丁会再次失效，届时再双击本脚本即可。")
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except KeyboardInterrupt:
        say()
        say("[i] 已取消")
        code = 130
    except Exception as e:
        say()
        say("[×] 未预期的错误：" + repr(e))
        code = 1
    sys.exit(code)
