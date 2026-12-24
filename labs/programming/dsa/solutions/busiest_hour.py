def busiest_hour(shifts, hours):
    change = [0] * (hours + 1)
    for start, end in shifts:
        change[start] += 1
        change[end] -= 1
    people = []
    now = 0
    for hour in range(hours):
        now += change[hour]
        people.append(now)
    return people
