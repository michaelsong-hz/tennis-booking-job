FROM python:3.11-alpine

RUN apk add --no-cache tzdata

RUN pip install pipenv
ENV PROJECT_DIR /app
WORKDIR ${PROJECT_DIR}
COPY Pipfile Pipfile.lock ${PROJECT_DIR}/
RUN pipenv install --system --deploy

COPY *.py ${PROJECT_DIR}/

CMD ["sh", "-c", "crontab /etc/cron.d/crontab && crond -f"]
