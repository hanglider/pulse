FROM python:3.13-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY worker.py .
USER 10001
ENTRYPOINT ["python", "-u", "worker.py"]
CMD ["consumer"]
