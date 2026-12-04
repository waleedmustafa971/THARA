FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npx vite build

FROM nginx:1.29-alpine
COPY templates/default.conf.template /etc/nginx/templates/default.conf.template
# Only THARA_API_KEY is substituted; nginx runtime variables such as $uri are left alone.
ENV NGINX_ENVSUBST_FILTER="^THARA_API_KEY$" THARA_API_KEY=""
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
