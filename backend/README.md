# WasteSense AI Backend API

## Overview

The WasteSense AI Backend is a Flask REST API that serves predictions from a trained machine learning model. It provides endpoints for health checks and waste level predictions based on meal, canteen, food category, date, and price information.

## Features

- ✅ **Health Check Endpoint** - Verify API status
- ✅ **Prediction Endpoint** - Get waste level predictions with confidence scores
- ✅ **CORS Support** - Enable frontend communication
- ✅ **Input Validation** - Comprehensive error checking
- ✅ **Robust Path Handling** - Works from any directory
- ✅ **Clear Error Messages** - Helpful JSON responses for debugging

## Project Structure

```
backend/
├── app.py              # Main Flask application
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## Installation

### Prerequisites

- Python 3.10+
- Trained ML model files at `../model/wastesense_model.joblib` and `../model/model_features.json`

### Setup

1. Install dependencies:

```bash
pip install -r backend/requirements.txt
```

2. Verify the model files exist:

```bash
ls ../model/
# Should show:
#   wastesense_model.joblib
#   model_features.json
```

## Running the Server

Start the Flask development server:

```bash
python backend/app.py
```

The server will start on `http://0.0.0.0:5000` with debug mode enabled.

Expected output:

```
======================================================================
WasteSense AI Flask Backend API
======================================================================

Starting server...
  Host: 0.0.0.0
  Port: 5000
  Debug: True

Endpoints:
  GET  http://localhost:5000/api/health
  POST http://localhost:5000/api/predict
...
```

## API Endpoints

### 1. Health Check

**Endpoint:** `GET /api/health`

**Description:** Verify that the API is running and the model is loaded.

**Response (200 OK):**

```json
{
    "status": "ok",
    "message": "WasteSense AI API is running"
}
```

**Example (curl):**

```bash
curl http://localhost:5000/api/health
```

**Example (Python):**

```python
import requests

response = requests.get('http://localhost:5000/api/health')
print(response.json())
```

---

### 2. Prediction

**Endpoint:** `POST /api/predict`

**Description:** Predict the waste level for a given record.

**Request Body (JSON):**

All fields are required:

```json
{
    "Meal": "Lunch",
    "Canteen_Section": "A",
    "Food_Category": "Vegetables",
    "Day_of_Week": "Monday",
    "Month": "July",
    "Weekend_or_Weekday": "Weekday",
    "Unit_Price_per_kg": 3.5
}
```

**Response (200 OK):**

```json
{
    "prediction": "LOW",
    "confidence": 37.66
}
```

**Field Explanations:**

| Field | Type | Example Values | Description |
|-------|------|-----------------|-------------|
| Meal | string | Breakfast, Lunch, Dinner | Meal type |
| Canteen_Section | string | A, B, C, D | Canteen location |
| Food_Category | string | Vegetables, Fruits, Dairy, Grains, Proteins | Type of food |
| Day_of_Week | string | Monday, Tuesday, ... Sunday | Day of the week |
| Month | string | January, February, ... December | Month name |
| Weekend_or_Weekday | string | Weekday, Weekend | Day classification |
| Unit_Price_per_kg | number | 1.5 to 8.0 | Price per kilogram |

**Example (curl):**

```bash
curl -X POST http://localhost:5000/api/predict \
  -H "Content-Type: application/json" \
  -d '{
    "Meal": "Lunch",
    "Canteen_Section": "A",
    "Food_Category": "Vegetables",
    "Day_of_Week": "Monday",
    "Month": "July",
    "Weekend_or_Weekday": "Weekday",
    "Unit_Price_per_kg": 3.5
  }'
```

**Example (Python):**

```python
import requests
import json

url = 'http://localhost:5000/api/predict'
data = {
    "Meal": "Lunch",
    "Canteen_Section": "A",
    "Food_Category": "Vegetables",
    "Day_of_Week": "Monday",
    "Month": "July",
    "Weekend_or_Weekday": "Weekday",
    "Unit_Price_per_kg": 3.5
}

response = requests.post(url, json=data)
print(json.dumps(response.json(), indent=2))
```

**Example (JavaScript/Frontend):**

```javascript
const data = {
    "Meal": "Lunch",
    "Canteen_Section": "A",
    "Food_Category": "Vegetables",
    "Day_of_Week": "Monday",
    "Month": "July",
    "Weekend_or_Weekday": "Weekday",
    "Unit_Price_per_kg": 3.5
};

fetch('http://localhost:5000/api/predict', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify(data)
})
.then(response => response.json())
.then(data => console.log(data));
```

## Error Handling

### Missing Required Field

**Status:** 400 Bad Request

**Response:**

```json
{
    "error": "Missing required fields: Food_Category"
}
```

### Invalid Data Type

**Status:** 400 Bad Request

**Response:**

```json
{
    "error": "Unit_Price_per_kg must be a number"
}
```

### Invalid JSON

**Status:** 400 Bad Request

**Response:**

```json
{
    "error": "Request body must be valid JSON"
}
```

### Model Not Loaded

**Status:** 500 Internal Server Error

**Response:**

```json
{
    "error": "Model is not available"
}
```

### Server Error

**Status:** 500 Internal Server Error

**Response:**

```json
{
    "error": "Internal server error"
}
```

## Testing

### Run the Test Suite

Test the API without starting the production server:

```bash
python test_backend_api.py
```

**Tests Included:**

1. ✓ Health check endpoint
2. ✓ Valid prediction request
3. ✓ Missing required field error
4. ✓ Invalid data type error
5. ✓ Invalid JSON format error
6. ✓ Multiple valid predictions

All tests should pass with output like:

```
======================================================================
✓ API is functional and ready for use
======================================================================
```

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| Flask | 2.3.2+ | Web framework |
| flask-cors | 4.0.0+ | Cross-origin request handling |
| pandas | 2.0.3+ | Data frame manipulation |
| joblib | 1.3.1+ | Model loading/saving |
| scikit-learn | 1.3.0+ | ML framework |

## Model Information

### Location

- **Model File:** `../model/wastesense_model.joblib`
- **Features File:** `../model/model_features.json`

### Model Specifications

- **Type:** Logistic Regression classifier
- **Input Features:** 7 (categorical + numerical)
- **Target Classes:** LOW, MODERATE, HIGH
- **Training Data:** 2,080 samples
- **Test Data:** 520 samples
- **Model Accuracy:** ~35.4%

## CORS Configuration

CORS is enabled to allow frontend applications to communicate with the API. This is configured in `app.py`:

```python
from flask_cors import CORS
CORS(app)
```

For production deployments, you may want to restrict CORS to specific origins:

```python
CORS(app, resources={r"/api/*": {"origins": "https://yourdomain.com"}})
```

## Path Handling

The API uses robust path handling to locate model files regardless of the working directory:

```python
def get_model_path():
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(backend_dir)
    model_dir = os.path.join(project_root, 'model')
    return model_dir
```

This ensures the model can be loaded from any working directory.

## Production Deployment

For production use, replace the development server with a production WSGI server:

### Option 1: Gunicorn (Linux/macOS)

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 backend.app:app
```

### Option 2: Waitress (Windows)

```bash
pip install waitress
waitress-serve --port=5000 backend.app:app
```

### Option 3: Docker

Create a `Dockerfile`:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 5000

CMD ["python", "backend/app.py"]
```

Build and run:

```bash
docker build -t wastesense-api .
docker run -p 5000:5000 wastesense-api
```

## Troubleshooting

### Model Not Loading

**Error:** `✗ WARNING: Model or features could not be loaded!`

**Solution:** Verify the model files exist:

```bash
ls ../model/wastesense_model.joblib
ls ../model/model_features.json
```

### CORS Errors in Frontend

**Error:** `Access to XMLHttpRequest blocked by CORS policy`

**Solution:** Ensure `flask-cors` is installed and CORS is enabled in `app.py`.

### Import Errors

**Error:** `ModuleNotFoundError: No module named 'flask'`

**Solution:** Install dependencies:

```bash
pip install -r backend/requirements.txt
```

## Future Enhancements

- [ ] Add authentication (JWT tokens)
- [ ] Add request logging and monitoring
- [ ] Implement batch prediction endpoint
- [ ] Add database for storing predictions
- [ ] Add model versioning and switching
- [ ] Add API documentation with Swagger/OpenAPI
- [ ] Add rate limiting
- [ ] Add caching for frequent requests

## License

Part of the WasteSense AI project. See project root for license information.

## Support

For issues or questions, refer to the main project documentation.
