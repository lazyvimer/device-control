FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt requirements.txt

RUN pip3 install -r requirements.txt
RUN mkdir /app/logs

COPY . .

CMD ["python3", "app.py"]
