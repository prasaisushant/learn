def unpack(text):
    stack = []
    current = []
    number = 0
    for c in text:
        if c.isdigit():
            number = number * 10 + int(c)
        elif c == "[":
            stack.append((current, number))
            current, number = [], 0
        elif c == "]":
            before, times = stack.pop()
            current = before + current * times
        else:
            current.append(c)
    return "".join(current)
