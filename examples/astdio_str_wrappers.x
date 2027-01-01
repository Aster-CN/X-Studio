#xiflook<>
## astdio.xh 的六个数值/文本 str 重载走纯 X 包装；
## bool/list 仍由编译器承载，下面同时保留它们的既有行为。
n = -42
w = loint(4294967297)
g = float(3.75)
f = floats(-1.25)
d = double(2.675)
text = "A\"B"
printif(str(n))
printif(str(w))
printif(str(g))
printif(str(f))
printif(str(d))
printif(str(text))
printif(str(true))
printif(str([1, "a"]))
