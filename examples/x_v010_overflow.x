## 无头示例：不使用 C/X 头。运行一下：int 的范围是 ±16，越界会明确报错
total = 10
total = total + 4
printif("before overflow: " + str(total))
total = total + 3
printif("this line is never reached")
