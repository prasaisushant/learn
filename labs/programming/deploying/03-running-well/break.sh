#!/bin/bash
# Starts a badly configured cash desk on port 8088.
cd "$(dirname "$0")" || exit 1
docker image inspect till > /dev/null 2>&1 || { echo "Run ./setup.sh first."; exit 1; }
docker rm -f broken > /dev/null 2>&1
docker build -q -t till:broken - > /dev/null <<'EOT'
FROM till
USER root
RUN printf '#!/bin/sh\necho "starting the cash desk"\nnode till.js\necho "ended"\n' > /app/start.sh && chmod 755 /app/start.sh
USER node
CMD ["/app/start.sh"]
EOT
docker run -d --name broken -p 8088:8080 -m 128m -e GRACEFUL=yes \
  -e NODE_OPTIONS=--max-old-space-size=2048 till:broken > /dev/null
echo "The cash desk runs on port 8088, in the container 'broken'."
