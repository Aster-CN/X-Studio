#xiflook<>
## 由 X 源程序编译并运行的原生 Windows 窗口
dif add（int/int……）：
    add=a+b+……
count = 3
title = "X v0.1.1 · 你的第一个 X 窗口"
message = "你好，Aster！"
message = message + "\n这个窗口由 X 源代码编译并运行。"
message = message + "\n\n1 + 2 + " + str(count) + " = " + str(add(1, 2, count))
uibox(title, message)
