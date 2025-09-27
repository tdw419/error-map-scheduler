FROM python:3.11-slim
WORKDIR /app
COPY scheduler/py/ /app/scheduler/py/
RUN python -m pip install --upgrade pip
CMD ["python", "scheduler/py/scheduler.py"]
