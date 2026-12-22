# X Studio 示例菜单不收回与补全异位修复 · 证据

- 日期：2026-12-22；授权：Aster m15238。
- 决定：`docs/decisions/0037-XStudio示例菜单与补全异位修复.md`。
- 版本不变：`X v0.1.1 Beta` / `0.1.1-beta` / `X v0.1.1` / `X-0.1.3` / `M-0.1.1` /
  `xcf-ir/0.2`，旧标签不动。

**重要告知：这是早期版本；X Studio 及生成物是可执行程序（Windows PE/.exe）；我们没有数字证书。**

## 改动

仅 `xlang/gui.py` 两处状态修复：示例分组 body 在收起时退出 pack；补全接受前把起始索引
解析为确定位置，再删除前缀、插入补全词并设置光标。新增 `tests/test_ui_reported_bugs.py`
三条真实 Tk 回归。没有改词表、语法或后端。

## 结果

| 项目 | 实测 |
|---|---|
| 旧行为：切换 F→H | F 按钮已不可见但 F frame 仍高 44 px；出现空栏位累积 |
| 旧行为：四空格后 `pri` + Enter | `value = 1\n printif   \n`，缩进与光标错误 |
| 修复后：F→H，H→O | F body manager 空，F 到 H 间隔回归头部紧凑；展开 H 正常占位，再关全部收回 |
| 修复后：Enter / Tab，X/C/Py | `    printif` / `    printf` / `    print`，光标在完整词后 |
| 修复后：行中 `pri + 1` 与中文前文 | `    printif + 1\n## 注释之后\n` 与中文前文保持正确，无居中添加空格 |
| 专项相关回归 | 三条新增以及分组/补全/失焦旧测试均过 |
| 全量 | `Ran 370 tests in 98.491s / OK (skipped=1)`；369 通过、1 既有符号链接权限 skip |

## 原始记录

- 全量日志：`D:\office\X\.tmp\ui-reported-full.log`（控制台 UTF-8 记录），SHA-256
  `b921e8cbfd5d72a4c0100bf35cba92462c551f9809c2646d55114029f68bfde7`。
- 根因探针与修复复测：`.tmp/gui_bug_probe.py`（本地诊断件，不入产品）；样例下拉实测
  frame manager/height，补全实测错误/正确字符串与光标。
- JSON 机器记录：同主题录文件。
- 存储：2026-12-22T13:34:56+08:00 `tools/xdisk.py --json`，X used 937,423,124 B，
  D free 184,300,924,928 B，headroom 76,926,742,528 B；`floor_ok/baseline_ok=true`，
  `over_baseline/experiment=false`，无告警。仅写 `D:\office\X`，无下载/新包/付费调用。

## 诚实边界

- 本证据只覆盖 Aster 报告的两处界面状态缺陷；不声称穷尽所有 GUI 问题。
- 当前默认 X 已有自有原生 x64/PE 后端；但编译器种子、GUI/Tk、C/Python 解析与原生兼容
  的借用回退仍依赖 CPython，不能称 X Studio 已完全去宿主或自举。
- 后续完全独立化只开始规划/盘点，尚未完成；不得把本轮 UI 修复当独立化成果。

第一署名（理论开发者 / 项目发起人）：Aster-ded（Aster）。第二署名（代码开发支持）：DSH Agent。
