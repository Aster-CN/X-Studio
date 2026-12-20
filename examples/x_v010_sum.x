## 无头示例：不使用 C/X 头。dif 是 X 的定义函数，本片只接入求和体。
## 省略号实参按顺序逐个累加，每一步都检查 ±16
dif sum（int/int……）：
    sum=a+b+……
printif("sum(1, 2, 3, 4) = " + str(sum(1, 2, 3, 4)))
printif("sum(-16, 16, 16) = " + str(sum(-16, 16, 16)))
