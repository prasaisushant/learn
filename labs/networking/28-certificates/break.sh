#!/usr/bin/env bash
# Two faults with certificates.
. "$(dirname "$0")/../lib.sh"
. "$(dirname "$0")/../pki.sh"
sed -i 's/www.chain.pem/www.pem/' "$RUN/nginx.conf"
issue anna anna email:anna@shop.example clientAuth -not_before 20250101000000Z -not_after 20260101000000Z
systemctl kill -s HUP netlab-nginx
echo "Something is broken now. On client:"
echo "1. curl https://www.shop.example/"
echo "2. curl --cert $PKI/anna.pem --key $PKI/anna.key https://api.shop.example/"
