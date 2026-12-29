# X v0.1.1 Beta · X Studio `Alt+C` 取消前台 X 控制台运行

- 日期：2026-12-29
- 决策：[ADR-0061](../decisions/0061-XStudio-AltC取消前台X控制台运行.md)
- 范围：X Studio 自身 X 模式前台运行的人机交互；不改 `xlang` 语言前端/IR/后端
- 版本：`X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2` 不变；旧标签、旧 `dist` 不动
- 状态：实现并完成定向/全量/真实界面验收；双端提交回执在文末追加

**告知不变：这是早期版本；X Studio 与生成程序是可执行程序，我们没有数字证书。**

## 依据与目标

`docs/specs/X-定义填空录-v0.1.md` §57–58 已登记 Aster 的第一手说明：X Studio
前台执行 X 程序时，`Alt+C` 可中止运行，包括纯 `while` 无限循环；保留源文件和
已显示的输出；独立生成的 exe 不带此快捷键。这项已登记缺口不要求新关键字、
新标准库函数或后端语义变化。

## 落地

| 文件 | 内容 |
|---|---|
| `xlang/proc.py` | 新增 `RunCancelled`；`run_clean` 增加可选 `cancel_event`，在读取线程轮询中响应取消，终止整个 Job Object，排空已经刷新的 stdout/stderr，再抛带部分输出的 `RunCancelled`。无事件路径成功和 12 秒超时逻辑保持原样。 |
| `xlang/gui.py` | 每次 X 控制台运行建立独立事件，`<Alt-c>`/`<Alt-C>` 设置它；忙且事件存在时显示“正在终止 X 控制器运行”；`run_cancelled` 回主线程后显示取消报告、保留输出与耗时并回到非忙状态；帮助说明同步。 |
| `xlang/dictionary.py` | “工作台命令”条目说明 `Alt+C`：仅 X Studio 前台运行、终止进程树、保留已显示输出，独立 exe 不内置。 |
| `tests/test_studio_cancel.py` | 4 条回归，覆盖真实进程树、成功路径不变、真实 Tk 绑定与真实 X 无限循环取消。 |

没有新增可见工具栏按钮：入口是快捷键、欢迎说明与字典。此前尝试的停止按钮因
1400 宽布局空间有限而撤去，未改变取消逻辑。

## 行为语义与边界

- 只对 X Studio 以 X 模式启动、当前正在运行的前台 X 控制台程序有效。不适用于
  “生成 EXE”、查看 IR、C/Python 借用宿主、X 原生 `uibox` 消息框或独立运行的 exe。
- 取消是终止 Windows Job Object 整棵进程树，不是语言级 `break`，不运行 finally/
  析构，不保证外部副作用回滚，也不是硬实时保证。
- 只保留已刷新到管道并被读取线程捕获的 stdout/stderr；未刷新缓冲或尚未计算的
  结果不能恢复。12 秒超时机制保留；两种结束都回 `run_idle`，不并发发 `run_done`
  或 `run_timeout`。
- 仍走默认自有 native-x64 的直接机器码/PE 路径；受支持 X 编译与执行不调用
  GCC/g++/CPython。种子与 Tk GUI 仍借 CPython，不是完全独立化。

## 自动化与真实界面验收

1. 新 `tests/test_studio_cancel.py`：
   `Ran 4 tests in 2.266s / OK`，exit0；日志 `.tmp/altc-targeted.log`，SHA-256
   `C4CDBD0DBEDB72639DEBA8156C98D7B3BCDB432A531EC2196CAC40CD18AA2F0E`。
   真实 native `while true` 程序编译后取消，耗时小于 12 秒，未出现超时/正常完成，
   事件负载保留取消前已输出的整数。
2. 最终全量：`python -B -X utf8 -m unittest discover -s tests -v`：
   **`Ran 498 tests in 227.977s / OK (skipped=1)`**，即 497 通过＋1 既有符号链接
   权限 skip、0 失败/错误，exit0。日志 `.tmp/altc-full.log`（UTF-16LE），
   SHA-256 `E04FD31938B04844C199951D552A050624B6985EEFD166D8FF241A3A9C0D0B6A`。
3. 真实界面脚本 `.tmp/altc_ui_capture.py` 未隐藏窗口，运行原生 `altc-loop.x`：

   ```text
   #xiflook<>
   i = 0
   printif("before-cancel-1")
   printif("before-cancel-2")
   while true:
       i = i + 1
   ```

   编译报告“未调用 g++、GCC 或 Python 宿主编译 X”，PE 16,384 bytes；待输出出现后
   向主窗生成 `Alt-c`，状态变为“已取消运行”，右侧保留 `before-cancel-1`、
   `before-cancel-2` 和取消耗时约 0.89 秒。事件转录
   `.tmp/altc-capture-result.json`（UTF-8，SHA-256
   `6155140D4759431735BE0ACA58298CDF6A90F1B603BB88776DA8BCA64B8C2E5C`）。

   ![X Studio Alt+C 取消后的真实界面](assets/XStudio-AltC取消运行-2026-12-29.png)

   截图 `docs/evidence/assets/XStudio-AltC取消运行-2026-12-29.png`，1400×900，
   249,276 B，SHA-256 `EA36615A132529E449A3E00214C16AC54B5228E8B444807FE24DCAAD3FD27398`。
4. 初次真实循环回归的取消事件设得过早，stdout 尚未有整数；测试改为等待“已生成
   native PE”并延迟 0.25 秒后触发，证明保留的是实际已输出内容而不是补造。
   没有因此修改语言输出语义。

本轮没有改变语言表面、`astdio.xh` 清单、字典条目数量或 native 导出数；
此前审计仍为 native_verified 17、额外通用定义由各自证据覆盖、五项仍仅登记。

## 存储与边界

- 写文档前 `.tmp/altc-predoc-xdisk.json`（2026-12-29T15:02:58+08:00）：
  X used **1,291,393,009 B**、D free **155,586,482,176 B**、headroom
  **48,212,299,776 B**；quota 50,000,000,000 B／floor 107,374,182,400 B；
  ok/floor_ok/baseline_ok=true、over_baseline/experiment=false、reasons/warnings=[]。
  - 写文档后 `.tmp/altc-postdoc-xdisk.json`（2026-12-29T15:07:40+08:00）：X used **1,291,396,723 B**、D free **155,586,424,832 B**、headroom **48,212,242,432 B**；ok/floor_ok/baseline_ok=true、over_baseline/experiment=false。较写前 used 增加 3,714 B，仍低于50GB基线、D可用高于100GiB。
- 只写 `D:\office\X`；无新增包、下载、系统/全局工具链改动、付费云调用或常驻任务。
- 链接运算符 `&`/`=&=` 的完整语义仍待第一手补全，未在本轮实现。本轮只补已登记
  的 Studio 交互，不是完整第一代原始库、全面三语言独立化、G4 或自举；xseed 0.3.0
  WIP 保持在原独立分支不动、不发布。

## 提交与双端推送回执

- 功能/测试/证据提交 **`d2cf1d911d4011d7e3d93ea6dd5867e743f3a866`**（`feat(xstudio): cancel foreground native X console runs with Alt+C`，14 文件、585 行新增/6 删除；树 `fa7775ec428ed297608528cf276f059ef9ed9af8`）已推 GitHub `Aster-CN/X-Studio` 与 Gitee `Aster-home/X-Studio` 的 `main`。Gitee 经既有 SSH 包装器普通快进；GitHub 本机 SSH 未用作成功证据，改由既有授权 Git Data API 上传与本地完全相同的 blob/tree/commit，校验树/提交 SHA 一致后 `force=false` 快进。推送后 GitHub API 复读 ref 与 Gitee `ls-remote` 及本地 HEAD 均为该 SHA，旧标签未移动。
- 推送后 `.tmp/altc-postpush-xdisk.json`（2026-12-29T15:11:05+08:00）：X used **1,292,124,809 B**、D free **155,585,671,168 B**、headroom **48,211,488,768 B**；quota 50,000,000,000／floor 107,374,182,400；ok/floor_ok/baseline_ok=true、experiment/over_baseline=false、reasons/warnings=[]。此回执文档另提交并双推同步；仍不改版本、旧标签、旧 dist 与 xseed 0.3.0 WIP，未重打包。
