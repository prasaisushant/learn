served = 0

def new_table(number, orders=[]):
    return {"number": number, "orders": orders}

def order(table, item, price):
    table["orders"].append((item, price))
    print(len(table["orders"]))

def bill(table):
    total = 0
    for item, price in table["orders"]:
        total += price
        return total

def serve(table):
    served = served + len(table["orders"])
    table["orders"].clear()

one = new_table(1)
two = new_table(2)
count = order(one, "coffee", 350)
order(one, "cake", 420)
order(two, "tea", 300)
print("table 1 has", count, "order after the first one")
print("bill 1:", bill(one))
print("bill 2:", bill(two))
serve(one)
print("served:", served)
