import csv
import json

with open("prices.csv", "w") as file:
    file.write('name,price\n"tea, green",2.50\ncake,4.50\n')
with open("menu.json", "w") as file:
    file.write('{"1": {"name": "tea, green"}, "2": {"name": "cake"}}')

prices = {}
for line in open("prices.csv").readlines()[1:]:
    name, price = line.split(",")
    prices[name] = float(price)

menu = json.load(open("menu.json"))
for number in [1, 2]:
    menu[number]["cents"] = int(prices[menu[number]["name"]] * 100)

menu["changed"] = {"kitchen", "bar"}
with open("menu.json", "w") as file:
    json.dump(menu, file)
print(open("menu.json").read())
