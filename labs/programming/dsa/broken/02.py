def shared_customers(first, second):
    result = []
    for customer in first:
        if customer in second and customer not in result:
            result.append(customer)
    result.sort()
    return result
