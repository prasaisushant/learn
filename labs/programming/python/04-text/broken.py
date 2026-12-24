line1 = "Harbour ;1240"
line2 = "station;910"

name1, sales1 = line1.split(",")
name2, sales2 = line2.split(";")
name1.strip().lower()

total = sales1 + sales2
print(f"{name1:<10}{sales1:>8}")
print(f"{name2:<10}{sales2:>8}")
print("{'total':<10}{total:>8}")
