FROM elixir:1.20-slim AS build
WORKDIR /app
ENV MIX_ENV=prod
COPY . .
RUN mix release

FROM debian:13-slim
WORKDIR /app
ENV LANG=C.UTF-8
COPY --from=build --chown=nobody /app/_build/prod/rel/stamps ./
USER nobody
CMD ["bin/stamps", "start"]
