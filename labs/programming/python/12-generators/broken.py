def numbers(lines):
    for line in lines:
        if line.strip():
            return int(line)


def pieces(values, size):
    piece = []
    for value in values:
        piece.append(value)
        if len(piece) == size:
            yield piece
            piece.clear()


data = ["4", "8", "", "15", "16", "23"]
values = numbers(data)
print("count:", sum(1 for _ in values))
for piece in list(pieces(values, 2)):
    print(piece, sum(piece) / len(piece))
