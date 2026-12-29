# ADR-0061：X Studio `Alt+C` 取消前台 X 控制台运行

- 日期：2026-12-29
- 状态：已实现并通过定向与真实界面验收；完整发布回执见证据包
- 署名：Aster-ded（Aster）为理论开发者／项目发起人；DSH Agent 为代码开发支持
- 版本：不改 `X v0.1.1 Beta`／`X-0.1.3`／`M-0.1.1`／`xcf-ir/0.2`，旧标签与旧 `dist` 不动

## 背景与第一手口径

`docs/specs/X-定义填空录-v0.1.md` §57–58 已登记 Aster 的说明：X Studio 前台运行 X
程序时，`Alt+C` 可中止当前运行，即使程序是纯 `while` 无限循环；保留源文件与界面
中已显示的输出；独立生成的 exe 不内置这个快捷键。该条与此前已确认的缺口语义不涉及
新关键字、新函数或 `astdio.xh` 导出，因此本轮只补 X Studio 已登记的真实 UI 能力，
不改语言表面。

## 实现

- `xlang/proc.py`：`run_clean(..., cancel_event: threading.Event | None = None)`；
  轮询读取线程期间先检查取消事件。触发后终止同一个 Windows Job Object（含继承
  输出管道的子进程／孙进程），等读取线程把已刷新输出排空，再抛出 `RunCancelled`
  （带 `command/stdout/stderr`）。未传事件时行为与原先一致；12 秒超时
  `TimeoutExpired` 及部分输出保留保持原样。
- `xlang/gui.py`：每次 X 模式 `run` 建立独立取消事件并传给 `_worker`；绑定
  `<Alt-c>` 与 `<Alt-C>` 到 `_action_cancel`。它只对当前进行中的 X 控制台运行生效；
  构建、IR、C/Python 借用宿主和 X 原生 GUI `uibox` 启动不在取消承诺内。
  取消时显示“正在终止 X 控制台运行”，`RunCancelled` 作为 `run_cancelled`
  交回 Tk 主线程，显示“运行已取消（Alt+C），整棵子进程树已终止”，保留部分输出、
  取消耗时并回到未忙状态。帮助输出与字典“工作台命令”条目也已说明该键。
- 本轮没有新增可见工具栏按钮（避免在 1400 宽窗口挤压原布局）；入口为键盘快捷键、
  首次欢迎说明与语言字典。

## 语义边界

- 这是 X Studio 对自身启动的前台运行的取消，不是 X 语言的 `break`，不是独立 exe
  的通用终止 API，也不是 C/Python 进程取消或任意进程管理器。
- 只保证已经刷新到标准输出／标准错误管道并被读取线程排空的字节会保留；尚未写出
  的用户计算或未刷新内部缓冲不承诺恢复。取消使进程树以终止方式结束，未运行
  finally／析构，也不保证外部副作用回滚。
- 取消由协作式事件在 `run_clean` 的短轮询中观察到，不是硬实时保证；超时机制仍是
  12 秒。按得太早（编译期间）先记录请求，会在启动后的下一次检查终止运行。
- 未修改原生后端生成的机器码，受支持 X 的真实编译／运行仍走自身 native-x64，
  不调用 GCC/g++/CPython；X Studio 种子与 Tk 界面继续借用 CPython，其他宿主回退
  规则不变。

## 验证

- 新增 `tests/test_studio_cancel.py` 4 条：真实子进程＋孙进程取消后 5 秒内返回且
  保留 `before-cancel`／`err-before-cancel`；无事件时成功路径不变；真实 Tk 中按下
  `Alt+C` 的绑定与事件设置；真实 X Studio `_worker` 编译的纯 `while true` 原生
  程序在 12 秒超时前取消、无 `run_done/run_timeout`、保留已输出整数。
- 定向新回归：`Ran 4 tests in 2.266s / OK`；与 dictionary、查找、既有 GUI 质量
  回归合并 45 条通过。真实界面截图来自未隐藏的 `XStudio`，程序先输出
  `before-cancel-1/2` 后进入无限循环；事件生成 `Alt-c` 后界面显示“已取消运行”
  及这两行，整体取消耗时小于 1 秒。截图、转录与全量结果见
  `docs/evidence/X-v0.1.1-M-0.1.1-XStudio-AltC取消前台X控制台运行-2026-12-29.md/.json`。

## 未完成与后续

同族第一手缺口中链接运算符 `&`/`=&=` 的完整操作数、优先级、可赋值性和输出规则
仍未冻结，等待 Aster 明示；C/Python 的 Studio 取消、GUI 运行取消与工具栏按钮不在
本轮范围。尚非完整原始库、完全独立 X Studio、G4 或自举。早期版本、可执行程序、
没有数字证书的告知继续保留。
