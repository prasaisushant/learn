from structures import TreeNode, tree_values

def balanced_from_sorted(nums):
    def build(lo, hi):
        if lo >= hi:
            return None
        middle = (lo + hi) // 2
        return TreeNode(nums[middle], build(lo, middle), build(middle + 1, hi))

    return build(0, len(nums))
