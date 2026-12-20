#xiflook<>
## X v0.1.1 · int（±2^32）/ 分支 / 循环 / dif 当前求和体
greeting = "X v0.1.1"
dif add（int/int……）：
    add=a+b+……
i = 0
even_sum = 0
odd_sum = 0
while i < 5:
    ifs i % 2 == 0:
        even_sum = even_sum + i
    else:
        odd_sum = odd_sum + i
    i = i + 1
ifs even_sum == 6:
    summary = "even=" + str(even_sum)
    summary = summary + ", odd=" + str(odd_sum)
    printif(greeting + " · " + summary)
else:
    printif("unexpected")
printif("add=" + str(add(even_sum, odd_sum, 1)))
printif("precedence=" + str(1 + 2 * 3))
