FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
RUN pip install --no-cache-dir --upgrade pip "setuptools>=78.1.1"
COPY app/requirements.txt app/requirements.txt
RUN pip install --no-cache-dir -r app/requirements.txt
RUN pip uninstall -y pip setuptools wheel
COPY app/ app/
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
CMD gunicorn --bind 0.0.0.0:${PORT:-8000} app.main:app
