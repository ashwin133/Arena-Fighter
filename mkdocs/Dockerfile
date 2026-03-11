FROM python:3.13-slim
WORKDIR /docs
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8085
CMD ["mkdocs", "serve", "--dev-addr=0.0.0.0:8085", "--config-file=mkdocs.yml"]
