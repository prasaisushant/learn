import subprocess
import sys


def pack(directory, target):
    command = f"tar czf {target} {directory}"
    subprocess.run(command, shell=True, capture_output=True)
    print("packed", directory)


def count_files(archive):
    output = subprocess.run(["tar", "tzf", archive], capture_output=True)
    return len([line for line in output.stdout.split("\n") if not line.endswith("/")])


pack(sys.argv[1], sys.argv[2])
print("files:", count_files(sys.argv[2]))
