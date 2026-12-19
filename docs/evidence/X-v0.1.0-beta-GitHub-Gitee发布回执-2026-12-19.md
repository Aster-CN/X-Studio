# X v0.1.0 Beta · GitHub / Gitee 正式发布回执

- 日期：2026-12-19 夜至 2026-12-20 00:03（Asia/Shanghai）
- 授权与宣告人：Aster-ded（Aster），X 语言理论开发者 / 项目发起人
- 代码开发支持：DSH Agent
- 依据：[Aster 的自举原始时代宣告与发布告知（ADR-0019）](../decisions/0019-自举原始时代与发布告知.md)、[公开宣言](../releases/自举原始时代宣言-2026-12-19.md)
- 状态：**GitHub 与 Gitee 两处独立 X 仓库均已成功推送 main 与附注标签 `v0.1.0-beta`，并通过各自 `git ls-remote` 核验。** 本文是 Git 托管回执，不是 GitHub/Gitee 网页 Release 对象或签名证书，也不表示自举完成。

## 重要告知

**X 语言与 X Studio 目前是早期版本，是可执行程序，我们没有数字证书。**

功能与兼容性尚不完整，仍可能有缺陷或发生不兼容变更，不承诺适用于生产、关键或高安全场景。交付或编译生成的程序包含 Windows PE 可执行文件（`.exe`）；项目没有 Authenticode 代码签名证书，无法提供“已验证发布者”身份，Windows SmartScreen、系统或防病毒软件可能提示未知发布者或风险。请只从下述独立 X 仓库的正式渠道获取并核对版本/哈希，不要为运行软件而关闭安全防护。

## 1. 实际推送

| 平台 | 对外仓库 | SSH remote（仅本人配置） | 结果 |
|---|---|---|---|
| GitHub | https://github.com/Aster-CN/X-Studio | `git@github.com:Aster-CN/X-Studio.git` | `git push -u origin ...` exit 0：`[new branch] main -> main`、`[new tag] v0.1.0-beta -> v0.1.0-beta`；分支已设 upstream `origin/main` |
| Gitee | https://gitee.com/Aster-home/X-Studio | `git@gitee.com:Aster-home/X-Studio.git` | `git push gitee ...` exit 0：`[new branch] main -> main`、`[new tag] v0.1.0-beta -> v0.1.0-beta` |

- 认证使用仓库内被 ignore 的 `.tmp/git-ssh-wrapper.cmd` 调用系统 OpenSSH，key 为只读认证材料 `D:/office/_keys/aster_release`；未把私钥内容复制进仓库、文档或回执，未修改 AsterAI 任何仓库或文件。
- 推送前 `git ls-remote origin` 与 `git ls-remote gitee` 均 exit 0 且没有 ref，说明 Aster 已创建的两个独立仓库为空；本回执是实际 push 成功后的结果，不是“已配置但待推”。
- 推送命令/日志 `.tmp/final-push-github-gitee.log`（2,206 B）SHA-256 `417E787B97F085D44E32078E285C216A0480C499F7D7FE9CE9FAC730C340CDB9`。`.tmp` 为本地被忽略临时证据，不随 Git 提交。

## 2. 发布对象（二者一致）

| 对象 | 值 |
|---|---|
| 发布分支 | `main` |
| 发布提交（release commit） | `bffa87cccad367939f233cbca9ddc54b4ac45766`（短 `bffa87c`） |
| 提交时间 | 2026-12-20 00:02:30 +08:00 |
| 提交者 | DSH Agent `<dsh-agent@local.invalid>`（仅本仓库本地身份，代码开发支持） |
| 提交主题 | `release: prepare X v0.1.0 beta with X Studio branding and bootstrap-era notice` |
| 附注标签 | `v0.1.0-beta` |
| 标签对象 | `a960d4ae1cc7859c4752c00e07c202983b326bf1` |
| 标签解引用提交 | `bffa87cccad367939f233cbca9ddc54b4ac45766` |
| 标签说明 | `X v0.1.0 Beta — X Studio; 自举原始时代启幕（2026-12-19）` |

标签从本地旧指针重定向到最终发布提交（此前未推送，所以没有改写远端历史）：纳入 `/?`/`help` 语言字典、图标/快捷方式集成、显著告知和 Aster 时代宣告。版本仍为 `X v0.1.0; compiler 0.1.0-beta; xcf-ir/0.2`。

## 3. 远端复核

在 2026-12-20 00:03:50 +08:00 左右分别执行 `git ls-remote origin`、`git ls-remote gitee`，均 exit 0，两个输出均逐字为：

```text
bffa87cccad367939f233cbca9ddc54b4ac45766	HEAD
bffa87cccad367939f233cbca9ddc54b4ac45766	refs/heads/main
a960d4ae1cc7859c4752c00e07c202983b326bf1	refs/tags/v0.1.0-beta
bffa87cccad367939f233cbca9ddc54b4ac45766	refs/tags/v0.1.0-beta^{}
```

- GitHub 输出日志 `.tmp/final-lsremote-github.txt` 与 Gitee `.tmp/final-lsremote-gitee.txt` 各 474 B，SHA-256 同为 `4CB71FF6CB447AD0F9831CA247F3ABADCF60630A897AAAB196B75CB3359E0A6E`，证明确实由两个独立仓库返回同一分支提交与同一附注标签对象/解引用提交。
- Gitee 公开 HTTPS 页面由工具实际读取为 HTTP 200，页面显示 `Aster-home/X-Studio`、`main`、`v0.1.0-beta`、提交 `bffa87c` 与发布树。GitHub 页面的匿名网页抓取本次会话超时（不是否定推送），其可访问性以 SSH `ls-remote` 成功、`push` 的成功退出及两端相同 refs 为据；不把抓取超时说成网页已验证，也未额外创建网页 Release 对象。
- 此后为写回本回执、最终账本而产生的文档提交可能使 `main` 前进；**发布标签仍固定指向 `bffa87c`**。最终 main 尖端由交付时的 `git ls-remote` 和 `git rev-parse HEAD` 报告。

## 4. 发布前复验

- 命令：`D:\Dev\Python\python.exe -B -X utf8 -m unittest discover -s tests -v`（工作目录 `D:\office\X`）。
- 结果：`Ran 241 tests in 50.309s`，`OK (skipped=1)`，exit 0；240 通过，1 条为既有符号链接权限 skip。专项覆盖 `test_xlang` 26、`test_xstudio` 7、`test_dictionary` 8、`test_xstudio_icon` 3。
- 版本：`python -B -X utf8 -m xlang version` 输出 `X v0.1.0; compiler 0.1.0-beta; xcf-ir/0.2`（不变）。
- 测试日志 `.tmp/final-beta-full-tests.log` 为 63,144 B，SHA-256 `5B46BC1C7CB8AF5BDB0BC8A9A6309C632CD7125B4D6641D480CE84EAAC5A7F1A`。
- 本次无语言/编译器/IR/后端语义改动；最后代码增量为图标标题栏集成，详见 [图标验收证据](XStudio-桌面图标与快捷方式-2026-12-19.md) / [JSON](XStudio-桌面图标与快捷方式-2026-12-19.json)。

## 5. 自举原始时代宣告

Aster-ded（Aster）于 2026-12-19 23:58 明示：“经过我们的共同合作努力现在起，X 语言（X Studio）正式进入自举原始时代”。公开宣言与告知已随发布提交保存于 [《自举原始时代宣言》](../releases/自举原始时代宣言-2026-12-19.md)，README 顶部、Beta 发布说明与 CHANGELOG 均显著呈现。

**时代已开启，不等于自举已完成。** 当前标准库、自有后端与自举仍需后续逐项实现；Python/Tk、g++/C++、CRT/UCRT、Win32 与 `uibox` 原型的借用边界保持原样。本发布不新增语言表面、不改 Beta 标识、不冻结未定定义、不宣称 G4 或稳定版。

## 6. 存储与收尾

- 写本回执前快照（`tools/xdisk.py --json`，checked_at `2026-12-20T00:03:55+08:00`）：X 已用 **34,949,060 B**；D 盘可用 **187,430,047,744 B**；距 100GiB 底线余量 **80,055,865,344 B**；`ok / floor_ok / baseline_ok` 均 true，`over_baseline / experiment` false，无 reasons/warnings。50GB 基线占用约 0.07%，CPU-only、无超基线实验、无下载安装、无后台常驻。
- 写入本回执 MD/JSON、最终补记后的机器快照与 JSON 文件哈希记入 [存储账本](../STORAGE-LEDGER.md) 和 [历史册](../history/历史册.md)；结构化数据见 [发布回执 JSON](X-v0.1.0-beta-GitHub-Gitee发布回执-2026-12-19.json)。
- 未做：购买/生成数字证书或签名 PE；创建网页 Release/GitHub Release；为仓库添加许可证；修改 AsterAI；宣称自举完成或为所有防病毒软件背书。
