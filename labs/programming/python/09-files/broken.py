import sys

path = sys.argv[1]
port = sys.argv[2]

out = open(path, "w")
for line in open(path):
    line = line.strip()
    if line.startswith("port"):
        line = "port=" + port
    out.write(line)
print("done")
