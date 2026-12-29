#xiflook<>
## 三引号字符串：正文保留换行、缩进和 #；转义规则与单行字符串相同。
notice = """第一行
    # 这里不是注释
第三行"""
label = '''三引号
也可以跨行'''
printif(notice)
printif(len(notice))
printif(str(notice))
printif(label)
printif(notice == "第一行\n    # 这里不是注释\n第三行")
