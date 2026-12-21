
FROM python:3.11-slim

WORKDIR /tests

# Install only the required browser dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium \
    chromium-driver \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["pytest", "-v", "--junitxml=/reports/selenium-results.xml", "--html=/reports/report.html", "--self-contained-html"]
