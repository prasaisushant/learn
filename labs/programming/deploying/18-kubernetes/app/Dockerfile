FROM node:24-slim
WORKDIR /app
ENV NODE_ENV=production
COPY package.json package-lock.json ./
RUN npm ci
COPY server.js ./
ARG VERSION
ENV VERSION=${VERSION}
USER 1000
CMD ["node", "server.js"]
