FROM maven:3.9-eclipse-temurin-25 AS build
WORKDIR /src
COPY pom.xml .
RUN mvn -q dependency:go-offline
COPY src ./src
RUN mvn -q package dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=target/lib

FROM eclipse-temurin:25-jre
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY --from=build /src/target/lib ./lib
COPY --from=build /src/target/orders-1.4.0.jar ./orders.jar
USER 10001
ENV JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=75"
CMD ["java", "-cp", "orders.jar:lib/*", "cafe.Orders"]
