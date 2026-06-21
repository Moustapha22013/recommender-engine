FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" python-dotenv livekit-api httpx
COPY main.py recommender.py ./
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
