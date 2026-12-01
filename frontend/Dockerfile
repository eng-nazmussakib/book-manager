# App image: the frontend is only static files, so a plain nginx web server is enough
FROM nginx:1.27-alpine

# Copy only what the browser needs (not node_modules or the tests)
COPY index.html /usr/share/nginx/html/
COPY css   /usr/share/nginx/html/css
COPY js    /usr/share/nginx/html/js
COPY views /usr/share/nginx/html/views

EXPOSE 80
