original = [["station", 910], ["harbour", 1240], ["closed", 0], ["empty", 0], ["market", 655]]
ranking = original

for row in ranking:
    if row[1] == 0:
        ranking.remove(row)

ranking = ranking.sort(key=lambda row: row[0], reverse=True)

for row in ranking:
    print(row[0], row[1])
print("First in the original:", original[0][0])
print("Rows in the original:", len(original))
