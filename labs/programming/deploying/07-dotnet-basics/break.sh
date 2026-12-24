#!/bin/bash
# Builds a broken image of the cash desk and starts it on port 8102.
cd "$(dirname "$0")" || exit 1
rm -rf broken && cp -r till broken && rm -rf broken/bin broken/obj broken/Dockerfile.chiseled
cat > broken/Dockerfile <<'EOT'
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY till.csproj .
RUN dotnet restore
COPY . .
RUN dotnet publish -c Release --no-restore -o /out

FROM mcr.microsoft.com/dotnet/runtime:10.0
WORKDIR /app
COPY --from=build /out .
USER $APP_UID
ENTRYPOINT ["dotnet", "Till.dll"]
EOT
docker rm -f broken > /dev/null 2>&1
docker build -q -t till-net:broken broken > /dev/null || exit 1
docker run -d --name broken -p 8102:8080 -e Till_Branch=market till-net:broken > /dev/null
echo "The folder broken/ and the image till-net:broken are ready. It should answer on port 8102."
