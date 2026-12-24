disks = ["root 42", "data 97", "", "backup 81", "logs n/a", "cache 60"]
critical = 0

for disk in disks:
    if not disk:
        break
    name, used = disk.split()
    if not used.isdecimal():
        print(name, "unknown")
    used = int(used)
    if used >= 60:
        print(name, "NOTICE")
    elif used >= 80:
        print(name, "WARNING")
    elif used >= 95:
        print(name, "CRITICAL")
        critical += 1
    else:
        print(name, "OK")
    print("critical disks:", critical)
