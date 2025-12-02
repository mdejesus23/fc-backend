# FC Backend - Shift Management API

A Flask-based REST API for managing workers and their shifts with timezone support, backed by Google Cloud Datastore.

## Table of Contents

- [Overview](#overview)
- [Prerequisites](#prerequisites)
- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Endpoints](#api-endpoints)
- [Testing](#testing)
- [Deployment](#deployment)
- [Troubleshooting](#troubleshooting)
- [Development](#development)

## Overview

This API provides endpoints to:

- **Manage Timezones**: Store and retrieve multiple timezone configurations
- **Manage Workers**: Create, read, update, and delete worker records
- **Manage Shifts**: Create, read, update, and delete worker shifts with overlap detection and validation

### Tech Stack

- **Framework**: Flask 3.1.2
- **Database**: Google Cloud Datastore
- **Python**: 3.8+
- **Testing**: pytest with mocks

## Prerequisites

### Required

- Python 3.8 or higher
- Google Cloud Project with:
  - Datastore API enabled
  - Service account with Datastore Editor role
  - Application Default Credentials (ADC) configured
- pip (Python package manager)

### Optional

- Docker (for containerized deployment)
- gcloud CLI (for GCP management)

## Project Structure

```
fc-backend/
├── app.py                 # Flask application & API routes
├── models.py              # Datastore model functions
├── requirements.txt       # Python dependencies
├── pytest.ini             # Pytest configuration
├── Dockerfile             # Container image definition
├── .env.example           # Example environment variables
├── test_models.py         # Unit tests for models
├── test_app.py            # Integration tests for API
├── README.md              # This file
├── README_TESTS.md        # Detailed testing guide
└── __pycache__/           # Python cache (auto-generated)
```

## Setup & Installation

### 1. Clone or Download the Project

```bash
cd /home/melnerdz/fc-backend
```

### 2. Create a Virtual Environment (Recommended)

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Google Cloud Authentication

#### Option A: Using Application Default Credentials (Recommended for Development)

```bash
gcloud auth application-default login
```

This creates credentials in `~/.config/gcloud/application_default_credentials.json`.

#### Option B: Using Service Account Key

1. Create a service account in GCP Console
2. Download the JSON key file
3. Set environment variable:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
   ```

#### Option C: Using gcloud ADC in Docker

Service account credentials can be mounted in Docker containers.

## Configuration

### Environment Variables

Create a `.env` file (optional, mainly for local development):

```bash
# .env
GCP_PROJECT_ID=fc-itw-melnard
FLASK_ENV=development
FLASK_DEBUG=True
PORT=5000
```

Load with python-dotenv:

```python
from dotenv import load_dotenv
load_dotenv()
```

### Datastore Setup

No manual schema setup is required—Datastore is schemaless. However, ensure these entity kinds exist (auto-created on first write):

- **Timezone**: Stores timezone strings by key
- **Worker**: Stores worker records with name and id
- **Shift**: Stores shift records with worker_id, start, end times, duration, and timezone info

## Running the Application

### Local Development

Start the Flask development server:

```bash
python3 app.py
```

Default output:

```
* Running on http://127.0.0.1:5000
```

Visit `http://localhost:5000/` in a browser or use curl to test endpoints.

### Using Gunicorn (Production-Ready)

Install gunicorn (optional):

```bash
pip install gunicorn
```

Run with gunicorn:

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

Flags:

- `-w 4`: 4 worker processes
- `-b 0.0.0.0:5000`: Bind to all interfaces on port 5000

### Using Docker

Build the image:

```bash
docker build -t fc-backend:latest .
```

Run the container:

```bash
docker run -p 5000:5000 \
  -e GOOGLE_APPLICATION_CREDENTIALS=/var/secrets/gcp/key.json \
  -v ~/.config/gcloud/application_default_credentials.json:/var/secrets/gcp/key.json:ro \
  fc-backend:latest
```

## API Endpoints

### Timezone Management

**Get All Stored Timezones**

```bash
curl http://localhost:5000/timezones
```

Response:

```json
{
  "timezones": [
    { "key": "team1", "timezone": "America/Los_Angeles" },
    { "key": "team2", "timezone": "Europe/London" }
  ]
}
```

**Get Timezone for a Key**

```bash
curl http://localhost:5000/timezone/team1
```

Response: `{"timezone": "America/Los_Angeles"}`

**Set Timezone for a Key**

```bash
curl -X POST http://localhost:5000/timezone/team1 \
  -H "Content-Type: application/json" \
  -d '{"timezone": "Europe/London"}'
```

Response (201 Created): `{"timezone": "Europe/London", "key": "team1"}`

### Worker Management

**List All Workers**

```bash
curl http://localhost:5000/workers
```

Response:

```json
[
  { "id": 123, "name": "Alice" },
  { "id": 124, "name": "Bob" }
]
```

**Create a Worker**

```bash
curl -X POST http://localhost:5000/workers \
  -H "Content-Type: application/json" \
  -d '{"name": "Charlie"}'
```

Response (201 Created): `{"id": 125, "name": "Charlie"}`

**Get Worker by ID**

```bash
curl http://localhost:5000/workers/123
```

Response: `{"id": 123, "name": "Alice"}`

**Update Worker**

```bash
curl -X PUT http://localhost:5000/workers/123 \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice Updated"}'
```

Response: `{"id": 123, "name": "Alice Updated"}`

**Delete Worker**

```bash
curl -X DELETE http://localhost:5000/workers/123
```

Response: `204 No Content`

### Shift Management

**List All Shifts**

```bash
curl http://localhost:5000/shifts
```

Response:

```json
[
  {
    "id": 456,
    "worker_id": 123,
    "start": "2025-12-02T09:00:00",
    "end": "2025-12-02T17:00:00",
    "duration_hours": 8.0
  }
]
```

**Create a Shift**

```bash
curl -X POST http://localhost:5000/shifts \
  -H "Content-Type: application/json" \
  -d '{
    "worker_id": 123,
    "start": "2025-12-02T09:00:00",
    "end": "2025-12-02T17:00:00",
    "tz_str": "America/Los_Angeles"
  }'
```

Response (201 Created):

```json
{
  "id": 456,
  "worker_id": 123,
  "start": "2025-12-02T09:00:00",
  "end": "2025-12-02T17:00:00",
  "duration_hours": 8.0
}
```

**Get Shift by ID**

```bash
curl http://localhost:5000/shifts/456
```

**Update Shift**

```bash
curl -X PUT http://localhost:5000/shifts/456 \
  -H "Content-Type: application/json" \
  -d '{
    "start": "2025-12-02T10:00:00",
    "end": "2025-12-02T18:00:00",
    "tz_str": "America/Los_Angeles"
  }'
```

**Delete Shift**

```bash
curl -X DELETE http://localhost:5000/shifts/456
```

### Shift Validation Rules

- **Duration**: Shift must not exceed 12 hours
- **Overlap**: A worker cannot have overlapping shifts
- **Timezone**: Must be a valid IANA timezone string (e.g., `America/Los_Angeles`, `Europe/London`)

Error responses:

```json
{
  "error": "Shift cannot exceed 12 hours."
}
```

## Testing

### Run All Tests

```bash
pytest -v
```

### Run Specific Test Suite

```bash
# Unit tests only
pytest test_models.py -v

# Integration tests only
pytest test_app.py -v
```

### Run Specific Test

```bash
pytest test_app.py::TestWorkerEndpoints::test_post_worker_valid -v
```

### Generate Coverage Report

```bash
pip install pytest-cov
pytest --cov=models --cov=app --cov-report=html
```

View the report:

```bash
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

### Test Structure

- **test_models.py**: Unit tests for Datastore model functions (20+ tests)
- **test_app.py**: Integration tests for Flask API endpoints (30+ tests)

See **README_TESTS.md** for detailed testing documentation.

## Deployment

### Deploy to Google Cloud Run

#### 1. Build the Docker Image

```bash
gcloud builds submit --tag gcr.io/fc-itw-melnard/fc-backend:latest
```

#### 2. Deploy to Cloud Run

```bash
gcloud run deploy fc-backend \
  --image gcr.io/fc-itw-melnard/fc-backend:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "FLASK_ENV=production"
```

#### 3. Set Service Account Permissions

Ensure the Cloud Run service account has Datastore Editor permissions:

```bash
gcloud projects add-iam-policy-binding fc-itw-melnard \
  --member=serviceAccount:fc-backend@fc-itw-melnard.iam.gserviceaccount.com \
  --role=roles/datastore.user
```

#### 4. Verify Deployment

```bash
gcloud run services describe fc-backend --platform managed --region us-central1
```

### Deploy to App Engine (Standard)

```bash
# Create app.yaml
cat > app.yaml <<EOF
runtime: python311
entrypoint: gunicorn -w 4 -b 0.0.0.0:8080 app:app
env: standard
EOF

# Deploy
gcloud app deploy
```

### Deploy to Cloud Functions (Serverless)

If converting to Cloud Functions (not recommended for this API structure, but possible):

```bash
gcloud functions deploy fc-backend \
  --runtime python311 \
  --trigger-http \
  --allow-unauthenticated \
  --entry-point=app
```

## Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'google.cloud'`

**Solution:**

```bash
pip install -r requirements.txt
```

### Issue: `google.auth.exceptions.DefaultCredentialsError`

**Solution:** Set up Google Cloud authentication:

```bash
gcloud auth application-default login
# OR
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

### Issue: Port 5000 Already in Use

**Solution:** Use a different port:

```bash
flask run --port 5001
# OR
python3 -c "from app import app; app.run(port=5001)"
```

### Issue: Tests Fail with `ImportError: No module named 'pytest'`

**Solution:**

```bash
pip install pytest pytest-mock
```

### Issue: Datastore Connection Fails in Tests

**Solution:** Tests should use mocks, not real Datastore. Ensure `@patch` decorators are applied.

### Issue: 404 Not Found on API Endpoints

**Solution:** Verify the Flask app is running and endpoints are accessible:

```bash
curl -v http://localhost:5000/timezone/test
```

Check Flask logs for errors.

## Development

### Adding New Endpoints

1. Create model functions in `models.py`
2. Add routes in `app.py`
3. Add unit tests in `test_models.py`
4. Add integration tests in `test_app.py`
5. Run tests to verify:
   ```bash
   pytest -v
   ```

### Code Style

- Follow PEP 8
- Use meaningful variable names
- Add docstrings to functions
- Mock external dependencies in tests

### Local Debugging

Enable Flask debug mode:

```python
app.run(debug=True)
```

Or set environment variable:

```bash
export FLASK_ENV=development
export FLASK_DEBUG=True
```

### Common Development Tasks

**Run tests with coverage:**

```bash
pytest --cov=models --cov=app -v
```

**Format code with black:**

```bash
pip install black
black *.py
```

**Lint with flake8:**

```bash
pip install flake8
flake8 *.py
```

## FAQ

**Q: Can I use SQLite instead of Datastore?**
A: Yes, but the models would need to be refactored. Consider using SQLAlchemy for compatibility.

**Q: How do I backup data?**
A: Use Google Cloud's Datastore export feature in the Cloud Console or `gcloud datastore export`.

**Q: Is authentication required?**
A: Not currently. Add Flask-HTTPAuth or similar for securing endpoints.

**Q: What's the maximum shift duration?**
A: 12 hours (enforced in `create_shift()` and `update_shift()`).

**Q: Can workers have overlapping shifts?**
A: No, the API prevents overlapping shifts for the same worker.

## Support & Documentation

- [Flask Documentation](https://flask.palletsprojects.com/)
- [Google Cloud Datastore Docs](https://cloud.google.com/python/docs/reference/google-cloud-datastore/latest)
- [pytz Timezone Documentation](https://pypi.org/project/pytz/)
- [pytest Documentation](https://docs.pytest.org/)

## License

This project is part of the FC internal shift management system.

## Contact

For issues or questions, contact the development team.

---

**Last Updated**: December 2, 2025
**Version**: 1.0.0
