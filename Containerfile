FROM python:3.14-slim

WORKDIR /app

VOLUME /app/static
VOLUME /app/instance

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY app.py ./
COPY models.py repository.py services.py ./
COPY templates ./templates

COPY container-resources/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 5000

ENTRYPOINT ["/entrypoint.sh"]
CMD [ "python", "app.py", "--host", "0.0.0.0" ]
