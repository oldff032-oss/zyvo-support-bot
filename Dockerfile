FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY support_bot.py .
CMD ["python", "support_bot.py"]