FROM node:22-slim AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN DATABASE_URL=postgres://localhost/build npm run build
FROM node:22-slim
WORKDIR /app
ENV MALLOC_ARENA_MAX=2 NODE_ENV=production
COPY --from=build /app ./
USER node
CMD ["sh","-c","npm run start -- -p ${PORT:-3000}"]
