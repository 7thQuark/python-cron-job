FROM python:3.12-slim
WORKDIR /app
COPY job.py show.py ./
CMD ["python", "-u", "job.py"]
