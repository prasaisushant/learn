def calculate(text):
    stack = []
    number, sign = 0, "+"
    for c in text + "+":                 # the extra + finishes the last number
        if c.isdigit():
            number = number * 10 + int(c)
        elif c in "+-*/":
            if sign == "+":
                stack.append(number)
            elif sign == "-":
                stack.append(-number)
            elif sign == "*":
                stack.append(stack.pop() * number)
            else:
                top = stack.pop()
                whole = abs(top) // number
                stack.append(whole if top >= 0 else -whole)
            number, sign = 0, c
    return sum(stack)
