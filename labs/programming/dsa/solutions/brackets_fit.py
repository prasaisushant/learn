def brackets_fit(text):
    partner = {")": "(", "]": "[", "}": "{"}
    stack = []
    for c in text:
        if c not in partner:
            stack.append(c)
        elif not stack or stack.pop() != partner[c]:
            return False
    return not stack
