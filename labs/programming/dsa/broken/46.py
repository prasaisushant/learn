from bisect import bisect_right

def best_jobs(begins, ends, pays):
    jobs = sorted(zip(ends, begins, pays))
    finished = [end for end, _, _ in jobs]
    best = [0]
    for i, (end, begin, pay) in enumerate(jobs):
        before = bisect_right(finished, begin, 0, i)
        best.append(best[before] + pay)
    return max(best)
