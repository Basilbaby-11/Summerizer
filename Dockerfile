# Build from project root: docker build -f Dockerfile .
FROM python:3.11-slim

WORKDIR /app

COPY backend/requirements-render.txt ./requirements-render.txt
RUN pip install --no-cache-dir -r requirements-render.txt

COPY backend/app ./app
COPY backend/start.sh ./start.sh
COPY frontend /frontend

RUN chmod +x start.sh && mkdir -p /app/data

ENV AI_PROVIDER=groq
ENV DATABASE_URL=sqlite:///./data/chatbot.db
ENV FRONTEND_DIR=/frontend
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["./start.sh"]
