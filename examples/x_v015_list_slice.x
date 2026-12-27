## X-0.1.5 前瞻：异构 list 的初始原生切片
## 这个示例不是完整原始库；它只演示当前已经实测的初始表面。
a = [1, "two", 2.5]
printif(a)
printif(len(a))
a.append(9)
a[-1] = 3
alias = a.lst
alias[1] = "TWO"
outer = [a.lst]
printif(outer)
printif(str(a))
printif(a[1])
printif(str(a[1]))
