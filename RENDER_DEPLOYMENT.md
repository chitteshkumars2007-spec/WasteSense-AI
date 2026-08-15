# WasteSense AI - Render Deployment Guide

## Overview

This guide provides the exact configuration needed to deploy WasteSense AI on Render as a single integrated web service.

**Architecture**: The Flask backend and HTML/CSS/JavaScript frontend are deployed together as one service.

```
┌─────────────────────────────────────────────────────────────┐
│                    Render Web Service                       │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Flask Application (http://your-app.onrender.com)   │  │
│  ├──────────────────────────────────────────────────────┤  │
│  │  Backend:                                            │  │
│  │  - /api/health      - Health check                  │  │
│  │  - /api/predict     - ML predictions                │  │
│  │  - /api/analytics   - Analytics data                │  │
│  │  - /api/insights    - Data insights                 │  │
│  │  - /api/upload-csv  - CSV upload                    │  │
│  │  - /api/dataset/*   - Dataset management            │  │
│  ├──────────────────────────────────────────────────────┤  │
│  │  Frontend (Static Files):                           │  │
│  │  - /                - index.html                    │  │
│  │  - /script.js       - JavaScript                    │  │
│  │  - /style.css       - Styling                       │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           ↑
                    Browser Requests
```

## Render Configuration

### Service Type
**Web Service** (not Static Site)

### Repository
```
Repository: chitteshkumars2007-spec/WasteSense-AI
Branch: main
```

### Build Configuration

**Build Command:**
```bash
pip install -r backend/requirements.txt
```

**Start Command:**
```bash
gunicorn backend.app:app
```

### Health Check
**Path:** `/api/health`
- Render will use this to verify the service is running
- The Flask app responds with `{"status": "ok", "message": "WasteSense AI API is running"}` on success

### Environment Variables
No environment variables are required for basic deployment. The PORT will be automatically assigned by Render.

**Optional - For Production Debugging:**
```
FLASK_ENV=production
```

### Port Configuration
- **Render assigns**: The `PORT` environment variable is automatically set by Render
- **Flask reads**: `port = int(os.environ.get("PORT", 5000))`
- **Default fallback**: 5000 (for local development)

## Deployment Steps

### 1. Prepare the Repository
Ensure your GitHub repository contains:
```
WasteSense-AI/
├── backend/
│   ├── app.py              (Flask application)
│   └── requirements.txt     (with gunicorn added)
├── frontend/
│   ├── index.html
│   ├── script.js           (uses window.location.origin)
│   └── style.css
├── model/
│   ├── wastesense_model.joblib
│   └── model_features.json
├── dataset/
│   └── food_waste.csv
└── [other files]
```

### 2. Create Render Web Service

1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click **"New +"** → **"Web Service"**
3. Connect your GitHub repository
4. Select the branch: **main**

### 3. Configure Service Settings

**Service Name**: `wastesense-ai` (or your preferred name)

**Environment**: `Python 3`

**Build Command**:
```bash
pip install -r backend/requirements.txt
```

**Start Command**:
```bash
gunicorn backend.app:app
```

**Health Check Path**: `/api/health`

**Plan**: Free tier recommended for testing (optional upgrade later)

### 4. Deploy

Click **"Create Web Service"** and wait for deployment to complete.

Render will:
1. Clone your repository
2. Run the build command
3. Install all Python dependencies (including gunicorn)
4. Start the Flask app with gunicorn
5. Assign a public URL (e.g., `https://wastesense-ai.onrender.com`)

### 5. Access Your App

Once deployed, visit:
```
https://your-service-name.onrender.com
```

The frontend will automatically load, and the JavaScript will use `window.location.origin` for all API calls.

## Frontend API Configuration

**Original (Development):**
```javascript
const API_BASE_URL = 'http://127.0.0.1:5000';
```

**Production (Render):**
```javascript
const API_BASE_URL = window.location.origin;
```

This ensures the frontend works seamlessly on:
- Local development: `http://127.0.0.1:5000`
- Render deployment: `https://your-service-name.onrender.com`
- Any other domain where you host the application

## Key Features

✅ **Single Deployment**: Frontend and backend in one service
✅ **No CORS Issues**: Same-origin requests work naturally
✅ **Static File Serving**: Flask serves HTML/CSS/JavaScript
✅ **Environment-Aware**: Uses Render's PORT automatically
✅ **Production Ready**: Gunicorn WSGI server instead of development Flask
✅ **Health Checks**: Render monitors application health
✅ **Auto-Restart**: Failed services automatically restart

## Testing After Deployment

### 1. Health Check
```bash
curl https://your-service-name.onrender.com/api/health
```

**Expected Response:**
```json
{"status": "ok", "message": "WasteSense AI API is running"}
```

### 2. Analytics Endpoint
```bash
curl https://your-service-name.onrender.com/api/analytics
```

**Expected Response:**
- JSON with dataset info, analytics data, and capabilities

### 3. Frontend
Open browser to:
```
https://your-service-name.onrender.com
```

**Expected:**
- WasteSense AI page loads
- Dashboard displays with real data
- Forms and charts function correctly
- CSV upload works
- Predictions generate

### 4. Prediction Test
Using the web UI or curl:
```bash
curl -X POST https://your-service-name.onrender.com/api/predict \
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

**Expected Response:**
```json
{
  "prediction": "LOW",
  "confidence": 87.50,
  "key_factors": [...],
  "explanation": "..."
}
```

## Troubleshooting

### Service Won't Start
- Check Render logs: Service page → "Logs"
- Verify build command runs without errors
- Ensure all dependencies are in `backend/requirements.txt`

### 502 Bad Gateway
- Frontend loaded but backend not responding
- Check if `/api/health` returns 200
- Verify Flask app is running (check logs)

### Static Files Not Serving
- Ensure `frontend/` files are in repository
- Check Flask configuration in `backend/app.py`
- Flask should have route for `/` and static files

### CORS Errors
- Should not occur with same-origin requests
- If present, verify `CORS(app)` is enabled in Flask
- Check that frontend uses `window.location.origin`

### CSV Upload Fails
- Verify `dataset/` directory exists in repo
- Check file size limit in Flask (50 MB default)
- Ensure Render has enough disk space

## Performance Notes

- **Free Tier**: Render spins down inactive services after 15 minutes
- **Production**: Upgrade to paid plan for always-on service
- **Cold Start**: First request after spin-down may take 30+ seconds
- **Gunicorn Workers**: Render assigns automatically based on plan

## Security Notes

✅ **Done in this deployment:**
- CORS enabled for flexibility
- No hardcoded credentials
- Environment variables used for sensitive config
- Production WSGI server (gunicorn)

⚠️ **Consider for production:**
- Add authentication if multi-user access needed
- Use environment variables for sensitive paths
- Enable HTTPS (Render provides by default)
- Implement rate limiting if needed
- Regular backups of uploaded datasets

## Local Development

To test locally before deploying:

```bash
# Install dependencies
pip install -r backend/requirements.txt

# Run Flask development server
python backend/app.py

# Open browser
# http://127.0.0.1:5000
```

The frontend will automatically use `http://127.0.0.1:5000` via `window.location.origin`.

## Deployment Checklist

- [ ] Repository contains all files (backend, frontend, model, dataset)
- [ ] `backend/requirements.txt` includes gunicorn
- [ ] `frontend/script.js` uses `window.location.origin` for API_BASE_URL
- [ ] `backend/app.py` reads PORT from environment variable
- [ ] All paths are relative (no hardcoded Windows paths)
- [ ] No hardcoded localhost/127.0.0.1 in production code
- [ ] Model files and dataset are in repository
- [ ] Health check endpoint `/api/health` works locally
- [ ] Flask serves frontend from `/` 
- [ ] CSV upload functionality tested locally

## Support

For issues:
1. Check Render service logs
2. Test endpoints locally with the same data
3. Verify dependencies in `requirements.txt`
4. Check GitHub repository structure matches above

---

**WasteSense AI v1.0 - Production Ready** ✅
