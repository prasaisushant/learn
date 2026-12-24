def cut_text(text):
    last = {c: i for i, c in enumerate(text)}
    result = []
    begin = end = 0
    for i, c in enumerate(text):
        end = max(end, last[c])
        if i == end:
            result.append(end - begin + 1)
            begin = i + 1
    return result
