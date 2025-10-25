FROM python:3.12

WORKDIR /app

COPY requirements.txt requirements.txt

RUN pip install --upgrade pip
RUN apt-get update && apt-get install -y postgresql-client
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install psycopg2 

COPY . .
COPY add_extensions.sql /docker-entrypoint-initdb.d/

EXPOSE 8080

CMD ["python", "app.py"]

