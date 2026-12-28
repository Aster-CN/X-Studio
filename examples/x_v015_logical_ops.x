#xiflook<>
## 逻辑运算独立前瞻切片：bool 操作数、优先级与短路
a = 3
b = 4
printif(a < b && !(a == b))
printif(a == b || b > 0)
printif(false && (1 / 0 == 0))
printif(true || (1 / 0 == 0))
