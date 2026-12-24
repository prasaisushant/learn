def turn_list(head):
    before = None
    node = head
    while node:
        after = node.next      # remember the way
        node.next = before     # turn the link
        before = node          # move both on
        node = after
    return before
