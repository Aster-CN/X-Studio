#xiflook<>
## X-0.1.3 · 初始基本数值、条件族与 dif 值返回示例
## int / float / floats / double 闭区间为 ±2^32；loint 为 ±2^64。
dif classify(x: int) -> str:
    ifs x < 0:
        ruturn "negative"
    ifs x == 0:
        ruturn "zero"
    else:
        ruturn "positive"

dif grade(score: int) -> str:
    if score >= 90:
        ruturn "A"
    elif score >= 60:
        ruturn "pass"
    else:
        ruturn "retry"

dif sumto(n: int) -> int:
    if n <= 0:
        ruturn 0
    else:
        ruturn n + sumto(n - 1)

i = int(4294967296)
l = loint(18446744073709551616)
half = floats(2.5)
precise = float(1.25)
printif(i)
printif(int(-4294967296))
printif(l)
printif(l - loint(1))
printif(sumto(5))
printif(classify(-7))
printif(grade(75))
printif(half + floats(0.5))
printif(precise + float(2.5))
