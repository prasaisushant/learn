def remove_from_end(head, n):
    ahead = behind = head
    for _ in range(n):
        ahead = ahead.next
    while ahead:
        ahead = ahead.next
        behind = behind.next
    behind.next = behind.next.next
    return head
