def brackets_fit(text):
    pairs = ["()", "[]", "{}"]
    stack = []
    for c in text:
        if c in "([{":
            stack.append(c)
        else:
            last = stack.pop()
            if last + c not in pairs:
                return False
    return True
