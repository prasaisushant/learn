def shorten(text):
    parts = []
    start = 0
    while start < len(text):
        end = start
        while end < len(text) and text[end] == text[start]:
            end += 1
        parts.append(text[start] + str(end - start))
        start = end
    new = "".join(parts)
    return new if len(new) < len(text) else text
