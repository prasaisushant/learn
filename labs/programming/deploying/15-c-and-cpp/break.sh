#!/bin/bash
# Makes a broken copy of the scale in the folder broken/.
cd "$(dirname "$0")" || exit 1
rm -rf broken && mkdir broken
cp scale/*.c scale/*.h scale/Makefile broken/
sed -i 's/ -lweigh / /' broken/Makefile
cat > broken/Dockerfile <<'EOT'
FROM gcc:15 AS build
WORKDIR /src
COPY . .
RUN make

FROM debian:12-slim
COPY --from=build /src/scale /usr/local/bin/scale
ENTRYPOINT ["scale"]
EOT
echo "The folder broken/ is ready. Build it with: docker build -t scale:broken broken"
