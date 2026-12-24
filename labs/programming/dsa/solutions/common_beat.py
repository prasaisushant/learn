def gcd(a, b):
    while b:
        a, b = b, a % b
    return a

def common_beat(periods):
    beat = 1
    for p in periods:
        beat = beat * p // gcd(beat, p)
    return beat
