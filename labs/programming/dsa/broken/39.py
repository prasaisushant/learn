def column_name(n):
    name = ""
    while n:
        n, letter = divmod(n, 26)
        name = chr(ord("A") + letter - 1) + name
    return name
