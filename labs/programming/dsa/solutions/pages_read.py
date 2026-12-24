from bisect import bisect_left

def pages_read(page, key):
    count = 0
    while page:
        keys, children = page
        count += 1
        i = bisect_left(keys, key)              # binary search inside the page
        if i < len(keys) and keys[i] == key:
            return [True, count]
        page = children[i] if children else None
    return [False, count]

# a page is [its keys, its children]. A leaf has no children: []
