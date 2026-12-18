FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY service/requirements.txt service/
RUN pip install --no-cache-dir -r service/requirements.txt
COPY service service
COPY web web
USER 10001
EXPOSE 8000
CMD ["uvicorn", "service.api:app", "--host", "0.0.0.0", "--no-access-log"]
