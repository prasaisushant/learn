#!/bin/bash
# Makes broken copies of the three boxes in the folder broken/.
cd "$(dirname "$0")" || exit 1
rm -rf broken && mkdir broken && cp -r box-1 box-2 box-3 broken/
sed -i 's/^FROM debian:13-slim/FROM debian:12-slim/' broken/box-1/Dockerfile
sed -i 's/ --allow-read=prices.json//' broken/box-2/deno.json
cat > broken/box-3/Dockerfile <<'EOT'
FROM perl:5.44-slim
WORKDIR /app
RUN cpanm --notest JSON
COPY receipts.pl .
CMD ["perl", "receipts.pl"]
EOT
echo "The folder broken/ is ready."
