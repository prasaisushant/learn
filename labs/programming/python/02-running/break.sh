#!/usr/bin/env bash
# Break-fix scenario. Do not read this file before you have solved it.
set -euo pipefail
cat > greet.py <<'EOF'

#!/usr/bin/env python3
branch = "Station"
opened = 7
print("Good morning,", brnch + "! Open for", opened, "hours.')
EOF
chmod 644 greet.py
echo "Created greet.py. Repair it until ./greet.py prints one line."
