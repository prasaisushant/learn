from bisect import bisect_right

def best_jobs(begins, ends, pays):
    jobs = sorted(zip(ends, begins, pays))
    finished = [end for end, _, _ in jobs]
    best = [0]                                       # best[i]: with the first i jobs
    for i, (end, begin, pay) in enumerate(jobs):
        before = bisect_right(finished, begin, 0, i)   # so many end at or before my beginning
        best.append(max(best[i], best[before] + pay))
    return best[-1]
