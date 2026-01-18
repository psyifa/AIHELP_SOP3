FROM node:18

WORKDIR /app

# install dependency
COPY package*.json ./
RUN npm install

# copy source code
COPY . .

# build frontend
RUN npm run build

# jalankan preview
CMD ["node", "node_modules/vite/bin/vite.js", "--host", "0.0.0.0"]

