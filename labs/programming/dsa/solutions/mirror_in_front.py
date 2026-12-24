from solutions.prefix_table import prefix_table

def mirror_in_front(text):
    k = prefix_table(text + "\0" + text[::-1])[-1]
    return text[k:][::-1] + text
