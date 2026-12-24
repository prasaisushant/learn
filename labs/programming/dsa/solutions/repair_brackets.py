def repair_brackets(text):
    letters = list(text)
    open_places = []
    for i, c in enumerate(text):
        if c == "(":
            open_places.append(i)
        elif c == ")":
            if open_places:
                open_places.pop()
            else:
                letters[i] = ""              # nobody opened it
    for i in open_places:
        letters[i] = ""                      # nobody closed it
    return "".join(letters)
