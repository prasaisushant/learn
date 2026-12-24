from contextlib import contextmanager


class Playlist:
    def __init__(self, songs):
        self.songs = songs

    def __len__(self):
        print(len(self.songs))

    def __iter__(self):
        return self.songs

    def __eq__(self, other):
        return self.songs == other

    def __repr__(self):
        print(f"Playlist({self.songs})")


volume = {"level": 5}


@contextmanager
def quiet():
    before = volume["level"]
    volume["level"] = 1
    yield
    volume["level"] = before


morning = Playlist(["Aurora", "Sunrise"])
print(len(morning), morning)
print([song.upper() for song in morning])
print(morning == Playlist(["Aurora", "Sunrise"]))
try:
    with quiet():
        raise RuntimeError("fire alarm")
except RuntimeError:
    pass
print("volume:", volume["level"])
