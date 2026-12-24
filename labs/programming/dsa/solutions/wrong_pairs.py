def wrong_pairs(nums):
    def sort(a):
        if len(a) <= 1:
            return a, 0
        middle = len(a) // 2
        left, wrong_left = sort(a[:middle])
        right, wrong_right = sort(a[middle:])
        count = wrong_left + wrong_right
        result = []
        i = j = 0
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                result.append(left[i])
                i += 1
            else:
                count += len(left) - i
                result.append(right[j])
                j += 1
        return result + left[i:] + right[j:], count

    return sort(nums)[1]
