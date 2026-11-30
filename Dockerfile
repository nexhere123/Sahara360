FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PORT=8000 SAHARA_DB=/app/data/sahara.sqlite3
COPY app.py /app/app.py
COPY static /app/static
RUN mkdir -p /app/data
EXPOSE 8000
CMD ["python", "app.py"]
