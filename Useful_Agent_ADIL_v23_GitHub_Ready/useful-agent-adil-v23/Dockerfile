FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV ADIL_DB=/data/adil.sqlite3
RUN useradd --create-home --uid 10001 adil && mkdir /data && chown adil:adil /data
USER adil
EXPOSE 4567
CMD ["python","-m","uvicorn","apps.useful_api:app","--host","0.0.0.0","--port","4567"]
