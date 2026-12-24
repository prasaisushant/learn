def rotate_right(items, k):
    def turn(left, right):
        while left < right:
            items[left], items[right] = items[right], items[left]
            left += 1
            right -= 1

    n = len(items)
    if n == 0:
        return
    k %= n
    turn(0, n - 1)
    turn(0, k - 1)
    turn(k, n - 1)
