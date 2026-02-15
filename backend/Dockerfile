FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 데이터 디렉토리 생성
RUN mkdir -p /app/data

# SQLite 경로를 볼륨 디렉토리로 고정
ENV DATABASE_URL=sqlite+aiosqlite:///./data/web_obsidian.db

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
