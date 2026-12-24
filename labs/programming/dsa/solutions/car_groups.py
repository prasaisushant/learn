def car_groups(goal, places, speeds):
    groups = 0
    last = 0                                     # when the group in front arrives
    for place, speed in sorted(zip(places, speeds), reverse=True):
        time = (goal - place) / speed
        if time > last:
            groups += 1
            last = time
    return groups
