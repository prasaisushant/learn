from functools import cmp_to_key

def largest_number(nums):
    def compare(a, b):
        if a + b == b + a:
            return 0
        return -1 if a + b > b + a else 1      # -1 means: a comes first

    texts = sorted(map(str, nums), key=cmp_to_key(compare))
    return "".join(texts).lstrip("0") or "0"
