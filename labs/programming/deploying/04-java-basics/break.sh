#!/bin/bash
# Builds and starts a broken version of the order service on port 8091.
cd "$(dirname "$0")" || exit 1
rm -rf broken && mkdir broken && cp -r orders/src orders/pom.xml broken/
cat > broken/Dockerfile <<'EOT'
FROM maven:3.9-eclipse-temurin-25 AS build
WORKDIR /src
COPY pom.xml .
COPY src ./src
RUN mvn -q package dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=target/lib

FROM eclipse-temurin:17-jre
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /src/target/lib ./libs
COPY --from=build /src/target/orders-1.4.0.jar ./orders.jar
USER 10001
CMD ["java", "-cp", "orders.jar:lib/*", "cafe.Order"]
EOT
docker rm -f broken > /dev/null 2>&1
docker build -q -t orders:broken broken > /dev/null || exit 1
docker run -d --name broken -p 8091:8080 orders:broken > /dev/null
echo "The folder broken/ and the image orders:broken are ready. The service should answer on port 8091."
