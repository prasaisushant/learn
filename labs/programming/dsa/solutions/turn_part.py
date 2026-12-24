from structures import ListNode

def turn_part(head, left, right):
    dummy = ListNode(0, head)
    anchor = dummy
    for _ in range(left - 1):
        anchor = anchor.next

    before, node = None, anchor.next
    for _ in range(right - left + 1):
        after = node.next
        node.next = before
        before = node
        node = after

    anchor.next.next = node      # the old first node points to the rest
    anchor.next = before         # the anchor points to the new first node
    return dummy.next
