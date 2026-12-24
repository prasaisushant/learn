import heapq

class NewsFeed:
    def __init__(self):
        self.clock = 0
        self.posts = {}                       # user -> [(time, message), ...]
        self.follows = {}

    def post(self, user, message):
        self.clock += 1
        self.posts.setdefault(user, []).append((self.clock, message))

    def follow(self, user, other):
        self.follows.setdefault(user, set()).add(other)

    def unfollow(self, user, other):
        self.follows.get(user, set()).discard(other)

    def feed(self, user):
        heap = []
        for u in self.follows.get(user, set()) | {user}:
            posts = self.posts.get(u, [])
            if posts:
                time, message = posts[-1]
                heap.append((-time, message, u, len(posts) - 1))
        heapq.heapify(heap)
        result = []
        while heap and len(result) < 10:
            _, message, u, i = heapq.heappop(heap)
            result.append(message)
            if i:
                time, message = self.posts[u][i - 1]
                heapq.heappush(heap, (-time, message, u, i - 1))
        return result
