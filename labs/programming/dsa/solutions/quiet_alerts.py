def quiet_alerts(events, pause):
    allowed_from = {}
    result = []
    for time, name in events:
        if time >= allowed_from.get(name, time):
            result.append([time, name])
            allowed_from[name] = time + pause
    return result
