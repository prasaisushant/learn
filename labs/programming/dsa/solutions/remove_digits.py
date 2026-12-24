def remove_digits(number, k):
    stack = []
    for digit in number:
        while k and stack and stack[-1] > digit:
            stack.pop()
            k -= 1
        stack.append(digit)
    if k:
        stack = stack[:-k]
    return "".join(stack).lstrip("0") or "0"
