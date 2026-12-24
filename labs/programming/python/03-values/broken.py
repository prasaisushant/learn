# Split the tips of the day between the people on duty
tips = input("Tips today: ")
people = input("People on duty: ")
each = tips / people
left = tips - each * people
print("Each one gets " + each)
print("Left over: " + left)
