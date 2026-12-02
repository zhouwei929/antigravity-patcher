# Antigravity 升级后一键重打补丁（Windows）

Antigravity 2.0 每次自动升级，都会把 `resources\bin\language_server.exe` 整个替换掉，
写在这个文件里的区域限制补丁随之失效，重新打开就会报：

```
Sorry, this account is not eligible to use Antigravity ...
not currently available in your location
```

这个仓库解决的就一件事：**升级完之后双击一次，补丁回来，不用重装、不用改设置**。

---

## 只想用，不想折腾

直接下 Release 里的 exe，解压双击就行，**不需要 Python、不需要装任何依赖**：

**[⬇ AntigravityRepatch-v1.0.0-win64.zip](https://github.com/zhouwei929/antigravity-patcher/releases/latest)**

流程：退出 Antigravity（含托盘图标）→ 双击 `AntigravityRepatch.exe` → 看到「补丁成功」即可。
已是补丁状态时会直接提示，不会重复改。

下面是从源码跑的用法，想自己改、自己打包的继续看。

---

## 它改了什么

只改 **5 个字节**，把 x64 汇编里的

```asm
cmp byte ptr [rax+8], 0 ; je xxxx      ; 读 hasValidAuth，为 0 就跳走
```

改成

```asm
mov byte ptr [rax+8], 1 ; nop ; nop    ; 直接当成已授权
```

文件总大小前后完全一致，不重打包、不增节、不动签名段以外的任何位置。
脚本跑完会自己逐字节比对备份，显示 `改动字节数：5` 就是正常的。

改之前自动备份成 `language_server.exe.agybak`（同目录）。

---

## 目录结构

```
antigravity-patcher/
├── patch.bat                         双击这个（通用版，自动定位 Python 与脚本）
├── Antigravity补丁-升级后双击重打.bat  原版启动器（路径写死，仅本机可用）
├── repatch.py                        补丁主程序（中文注释，全部逻辑在这里）
├── fetch-source.py                   一键拉取上游补丁源码到 .\source
├── 使用说明.txt                       面向普通用户的操作说明
├── build.bat                         自己打包 exe 用（需要 pip install pyinstaller）
└── source/                           补丁源码（由 fetch-source.py 生成，未入库）
```

`repatch.py` 同时支持两种运行方式：源码跑时读同目录 `source/`，打成 exe 后读内置的
`patcher` 包（`FROZEN` 标志区分），两种都不用手工改路径。

---

## 用法

### 1. 准备源码

```bash
python fetch-source.py
```

会把上游 Open AG Patcher 的 `source/` 拉到本地。脚本内置多个镜像地址，
按顺序尝试，原仓库不可用时会自动切到镜像：

- `trustybird/AvenCores-open-antigravity-patcher`（当前可用，实测 26 个文件）
- `AvenCores/open-antigravity-patcher`（原作者仓库，时有时无）

不联网的机器可以从上游仓库网页手动下载 zip，把里面的 `source` 目录拷到本目录即可。

### 2. 装依赖

```bash
python -m pip install packaging
```

### 3. 双击 `patch.bat`

脚本会自动：

1. 关掉 `Antigravity.exe` 和 `language_server.exe`（有未保存内容请先保存）
2. 定位 `language_server.exe`，校验版本号下限
3. 判断当前是否已打过补丁（已打过直接退出，不会重复改）
4. 预检补丁特征是否唯一命中，命不中就停手，不做任何写入
5. 备份 → 打补丁 → 校验状态 → 逐字节比对确认只动了 5 字节

看到

```
[√] 补丁成功，现在可以启动 Antigravity 了
改动字节数：5 （正常应为 5）
```

就可以正常打开了。

---

## 还原

```bat
cd /d "%LOCALAPPDATA%\Programs\antigravity\resources\bin"
del language_server.exe
ren language_server.exe.agybak language_server.exe
```

或者从 Antigravity 安装包重新覆盖安装，效果一样。

---

## 常见提示对照

| 提示 | 含义 | 处理 |
|---|---|---|
| `找不到补丁特征` | Antigravity 改了内部结构，当前算法不适用 | 别硬改，等上游补丁更新。程序不会被改坏 |
| `缺少依赖 packaging` | Python 环境缺包 | `python -m pip install packaging` |
| `还有进程没关掉` | 托盘图标里还挂着 | 右键托盘图标退出后重跑 |
| `当前已经是补丁状态` | 补丁还在 | 仍进不去就是账号地区 / 配额 / 服务端限制，与补丁无关 |
| 补丁成功但仍报 HTTP 500 / 403 | Google 服务端判定 | 换账号，本地补丁管不到 |

---

## 适用范围

- 已在 **2.34.0 / 2.36.0** 上实测通过
- 版本低于补丁支持的最低版本时脚本会拒绝执行
- 只处理 Antigravity 2.0 的 `language_server.exe`；IDE、CLI（agy）、VS Code 扩展请用上游工具的对应菜单

---

## 声明

- 补丁算法来自 Open AG Patcher（GPL-3.0），镜像地址
  [trustybird/AvenCores-open-antigravity-patcher](https://github.com/trustybird/AvenCores-open-antigravity-patcher)，
  原作者仓库 `AvenCores/open-antigravity-patcher`。
  `repatch.py` 的启动器与自动化包装由本仓库维护，源码目录不入库、由脚本从上游拉取。
- 本项目遵循 **GPL-3.0**。
- 该补丁绕过的是 Google 对账号地区的判定，属于违反其服务条款的做法，账号存在被风控的可能，请自行权衡。
- Antigravity 每升级一次补丁就失效一次，这是必然规律，重跑 `patch.bat` 即可。
