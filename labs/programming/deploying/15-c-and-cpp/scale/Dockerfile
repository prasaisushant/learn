FROM gcc:15 AS build
WORKDIR /src
COPY . .
RUN make clean && make && make install DESTDIR=/out

FROM debian:13-slim
COPY --from=build /out /
RUN ldconfig
USER nobody
ENTRYPOINT ["scale"]
