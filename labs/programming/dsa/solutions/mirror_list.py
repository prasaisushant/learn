def mirror_list(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next

    before = None
    while slow:
        after = slow.next
        slow.next = before
        before = slow
        slow = after

    left, right = head, before
    while right:
        if left.val != right.val:
            return False
        left, right = left.next, right.next
    return True
