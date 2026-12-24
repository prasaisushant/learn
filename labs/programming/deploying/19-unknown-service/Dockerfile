FROM gcc:15 AS build
COPY secret/theatre.c .
RUN gcc -O2 -static -s -o /x theatre.c

FROM scratch
COPY --from=build /x /opt/bin/kasse2
USER 1000
ENTRYPOINT ["/opt/bin/kasse2"]
