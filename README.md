# Notes Board CI/CD

Small Flask web application that stores notes in a PostgreSQL database, with a Jenkins pipeline
that lints, builds, deploys (two Docker containers) and tests it with Selenium (third container).

| Path | Purpose |
|---|---|
| `app/` | Flask application, `Dockerfile`, `requirements.txt` |
| `selenium-tests/` | Selenium test cases + `Dockerfile` for the test image |
| `Jenkinsfile` | Declarative pipeline (lint, build, deploy, test, email) |
| `.flake8` | Linting rules |

The Jenkins pipeline starts automatically on every push through a GitHub webhook.
