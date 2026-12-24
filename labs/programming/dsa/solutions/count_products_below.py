def count_products_below(numbers, limit):
    if limit <= 1:
        return 0
    product = 1
    left = total = 0
    for right, x in enumerate(numbers):
        product *= x
        while product >= limit:
            product //= numbers[left]
            left += 1
        total += right - left + 1
    return total
