FROM eclipse-temurin:25-jdk AS build
WORKDIR /src
COPY Trouble.java .
RUN javac -d out Trouble.java

FROM eclipse-temurin:25-jre
RUN useradd --uid 10001 --no-create-home app && mkdir /dumps && chown app /dumps
COPY --from=build /src/out /app
USER 10001
CMD ["java", "-cp", "/app", "Trouble"]
