#xiflook<>
## X-0.1.3 · 初始基本数值、条件与 dif 值返回示例
dif classify(x: int) -> str:
    if x < 0:
        ruturn "negative"
    elif x == 0:
        ruturn "zero"
    else:
        ruturn "positive"

dif sumto(n: int) -> int:
    if n <= 0:
        ruturn 0
    else:
        ruturn n + sumto(n - 1)

big = loint(200) + loint(50)
half = floats(2.5)
precise = float(1.25)
printif(sumto(5))
printif(classify(-7))
printif(big / loint(3))
printif(half + floats(0.5))
printif(precise + float(2.5))
