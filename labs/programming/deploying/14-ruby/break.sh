#!/bin/bash
# Makes a broken copy of the booking in the folder broken/.
cd "$(dirname "$0")" || exit 1
rm -rf broken && cp -r booking broken
sed -i 's/^FROM ruby:4.0 AS/FROM ruby:4.0-slim AS/' broken/Dockerfile
cat > broken/start.sh <<'EOT'
#!/bin/bash
# Starts the booking on port 8151.
docker rm -f broken > /dev/null 2>&1
docker run -d --name broken -p 8151:3000 -e RAILS_MASTERKEY=eda736ea1f90afe86bac3e330a514f16 -e ALLOWED_HOST=booking.example.com booking:broken
EOT
chmod +x broken/start.sh
echo "The folder broken/ is ready. Build it with: docker build -t booking:broken broken"
