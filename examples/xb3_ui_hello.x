#x headed
# XB3 原型：真实 X 片段经自有小前端编译为带原生消息框的 Windows GUI 程序。
# uibox 是 DSH 的临时内建名，未获标准库审定；不是稳定语法。
dif sum（int/int……）：
    sum=a+b+……
uibox（"X 语言 · 原生 UI 首片", "你好，Aster！\n这是由 X 源码经自有小前端编译成的 Windows 窗口。\n\n1 + 2 + 3 = " + str（sum（1，2，3）） + "\n关闭这个窗口后程序退出。"）
