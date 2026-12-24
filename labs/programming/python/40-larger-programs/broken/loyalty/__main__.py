import sys

from loyalty.core import stamp

print("this coffee is free!" if stamp(sys.argv[1]) else "one more stamp")
