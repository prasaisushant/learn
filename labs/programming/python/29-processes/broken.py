from concurrent.futures import ProcessPoolExecutor

SALES = {
    "station": "390 250 410",
    "harbour": "450 450",
    "market": "390 2S0",
    "airport": "250",
}
totals = {}


def add_up(branch):
    totals[branch] = sum(int(cents) for cents in SALES[branch].split())


with ProcessPoolExecutor(4) as pool:
    pool.map(add_up, SALES)

for branch in SALES:
    print(branch, totals.get(branch, "nothing"))
