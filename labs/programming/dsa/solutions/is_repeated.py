from solutions.prefix_table import prefix_table

def is_repeated(text):
    k = prefix_table(text)[-1]
    return k > 0 and len(text) % (len(text) - k) == 0
