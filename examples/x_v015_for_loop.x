## X-0.1.5 前瞻：for i in 最大值 / break / continue
total = 0
for i in 5:
    total = total + i
printif(total)

for i in 6:
    if i == 2:
        continue
    if i == 5:
        break
    printif(i)

limit = 3
for i in limit:
    limit = 0
    printif(i)
