def next_larger_in_circle(nums):
    n = len(nums)
    answer = [-1] * n
    waiting = []
    for step in range(2 * n):
        x = nums[step % n]
        while waiting and nums[waiting[-1]] < x:
            answer[waiting.pop()] = x
        if step < n:
            waiting.append(step)
    return answer
