import argparse

parser = argparse.ArgumentParser()
parser.add_argument("files", nargs="+")
parser.add_argument("--max", default=100)
parser.add_argument("--strict", type=bool, default=False)
args = parser.parse_args()

too_long = 0
for name in args.files:
    try:
        count = len(open(name).readlines())
    except OSError:
        print("cannot read", name)
        continue
    print(name, count)
    if count > args.max:
        print("WARNING: too long:", name)
        too_long += 1

if args.strict:
    exit(too_long)
