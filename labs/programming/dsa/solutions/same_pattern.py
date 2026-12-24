def same_pattern(first, second):
    if len(first) != len(second):
        return False
    there, back = {}, {}
    for a, b in zip(first, second):
        if there.setdefault(a, b) != b or back.setdefault(b, a) != a:
            return False
    return True
