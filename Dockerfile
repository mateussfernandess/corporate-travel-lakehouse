FROM python:3.12-slim
WORKDIR /app
COPY requirements-dev.txt requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home app && mkdir -p data reports && chown -R app data reports
USER app
CMD ["python", "-m", "scripts.demo"]
