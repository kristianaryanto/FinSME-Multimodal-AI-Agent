# Gunakan image yang sudah menyertakan dependencies untuk puppeteer/chromium
FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy

# Set up environment untuk Node.js
USER root
RUN apt-get update && apt-get install -y curl
RUN curl -sL https://deb.nodesource.com/setup_18.x | bash -
RUN apt-get install -y nodejs

USER pwuser
WORKDIR /usr/src/app

COPY package*.json ./
RUN npm install

COPY . .

CMD [ "node", "index.js" ]