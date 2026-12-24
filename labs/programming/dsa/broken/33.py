def cut_text(text):
    result = []
    begin = end = 0
    last = {}
    for i, c in enumerate(text):
        last[c] = i
        end = max(end, last[c], text.rfind(c, 0, begin + 9))
        if i == end:
            result.append(end - begin + 1)
            begin = i + 1
    return result
