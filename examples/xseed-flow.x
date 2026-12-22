#xiflook<>
## xseed 0.2.0 · 有界 int 的比较、分支与循环
i = 0
even_sum = 0
odd_sum = 0
while i < 6:
    if i % 2 == 0:
        even_sum = even_sum + i
    else:
        odd_sum = odd_sum + i
    i = i + 1
printif(even_sum)
printif(odd_sum)
if even_sum == 6:
    printif("even-sum-ok")
elif even_sum == 0:
    printif("unreachable-elif")
else:
    printif("unreachable-else")
if odd_sum < 10:
    printif("odd-small")
elif odd_sum == 9:
    printif("odd-nine")
else:
    printif("odd-large")
