from collections import defaultdict

def large_folders(files, limit):
    size = defaultdict(int)
    for path, amount in files:
        size["/"] += amount
        parts = path.split("/")[1:-1]               # without the empty beginning and the file name
        folder = ""
        for part in parts:
            folder += "/" + part
            size[folder] += amount
    return sorted(f for f in size if size[f] >= limit)
