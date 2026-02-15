FROM node:20-slim

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .

EXPOSE 5173

# Vite 개발 서버를 실행하며 모든 호스트에서 접속 가능하도록 설정
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
