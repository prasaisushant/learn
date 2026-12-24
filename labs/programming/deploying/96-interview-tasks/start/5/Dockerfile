FROM eclipse-temurin:25-jdk AS build
WORKDIR /src
COPY Main.java .
RUN javac Main.java

FROM eclipse-temurin:25-jre
WORKDIR /app
COPY --from=build /src/*.class ./
CMD ["java", "-Xms2g", "-Xmx2g", "-XX:+AlwaysPreTouch", "Main"]
