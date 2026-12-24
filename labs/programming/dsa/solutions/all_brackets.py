def all_brackets(n):
    result = []

    def go(text, opened, closed):
        if closed == n:
            result.append(text)
            return
        if opened < n:
            go(text + "(", opened + 1, closed)
        if closed < opened:
            go(text + ")", opened, closed + 1)

    go("", 0, 0)
    return result
