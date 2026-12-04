FROM node:22-alpine AS base

WORKDIR /app

COPY package*.json . 
RUN npm ci 

FROM base AS dev

COPY . .

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

FROM base AS build 

# Vite lê VITE_* no build. Em produção, passe a URL pública do backend.
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=${VITE_API_URL}

COPY . . 
RUN npm run build 

FROM nginx:alpine AS prod

RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/default.conf

COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]