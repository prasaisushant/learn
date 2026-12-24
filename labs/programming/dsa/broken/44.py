def car_groups(goal, places, speeds):
    groups = 0
    last = 0
    for place, speed in list(zip(places, speeds))[::-1]:
        time = (goal - place) / speed
        if time > last:
            groups += 1
            last = time
    return groups
