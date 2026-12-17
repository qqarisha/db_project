
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app/car_rental_app

COPY car_rental_app/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY car_rental_app/app ./app

COPY analytical_queries.sql /app/analytical_queries.sql

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
