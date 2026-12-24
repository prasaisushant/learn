FROM gcc:15 AS build
WORKDIR /src
COPY scale.c .
RUN gcc -O2 -static -o scale scale.c

FROM scratch
COPY --from=build /src/scale /scale
USER 65534:65534
CMD ["/scale"]
