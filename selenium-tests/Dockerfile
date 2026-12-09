# Separate image that contains the Selenium test cases and everything they need
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tests

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The application container is reachable by its name on the shared Docker network
ENV BASE_URL=http://notes_app:5000

# JUnit XML report goes to /tests/reports (bind-mounted by Jenkins)
CMD ["pytest", "-v", "--junitxml=reports/report.xml", "test_notes_app.py"]
