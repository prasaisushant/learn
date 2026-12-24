def insertion_sort(a):
    for i in range(1, len(a)):
        card = a[i]
        j = i
        while j > 0 and a[j - 1] > card:
            a[j] = a[j - 1]
            j -= 1
        a[j] = card
