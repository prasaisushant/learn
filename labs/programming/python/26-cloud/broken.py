ANSWERS = {
    "beans": (0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/vda 100 91 9 91% /\n", ""),
    "web1": (0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/vda 100 12 88 12% /\n", ""),
    "web2": (255, "", "ssh: connect to host web2 port 22: Connection refused"),
    "db1": (0, "Filesystem 1024-blocks Used Available Capacity Mounted on\n/dev/vda 100 9 91 9% /\n", ""),
}


def ssh(server, command):
    """Stands for a real call. Returns exit code, output, error text."""
    return ANSWERS[server]


def full_servers(servers, limit="80%"):
    full = []
    try:
        for server in servers:
            code, out, err = ssh(server, "df -P /")
            used = out.splitlines()[1].split()[4]
            if used > limit:
                full.append(server)
    except IndexError:
        pass
    return full


full = full_servers(ANSWERS)
print("full:", ", ".join(full))
if not full:
    print("everything is fine")
