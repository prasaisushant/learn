def days_until_warmer(temps):
    answer = [0] * len(temps)
    waiting = []                      # positions of days without an answer
    for i, t in enumerate(temps):
        while waiting and temps[waiting[-1]] < t:
            day = waiting.pop()
            answer[day] = i - day
        waiting.append(i)
    return answer
