import heapq

def least_effort(heights):
    rows, cols = len(heights), len(heights[0])
    done = [[False] * cols for _ in range(rows)]
    heap = [(0, 0, 0)]
    while heap:
        effort, r, c = heapq.heappop(heap)
        if (r, c) == (rows - 1, cols - 1):
            return effort
        if done[r][c]:
            continue
        done[r][c] = True
        for r2, c2 in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= r2 < rows and 0 <= c2 < cols and not done[r2][c2]:
                step = abs(heights[r2][c2] - heights[r][c])
                heapq.heappush(heap, (max(effort, step), r2, c2))
