# WasteSense AI - Quick Start Guide

## ⚡ Get Started in 5 Minutes

### Prerequisites
- Python 3.10+
- Pip or Conda

### Step 1: Navigate to Project (30 seconds)

```bash
cd "g:\Machine Learning\New ML\WasteSense-AI"
```

### Step 2: Install Dependencies (2 minutes)

**For ML Pipeline:**
```bash
pip install -r requirements.txt
```

**For Backend API:**
```bash
pip install -r backend/requirements.txt
```

Or install both:
```bash
pip install -r requirements.txt -r backend/requirements.txt
```

### Step 3: Start the Flask API (30 seconds)

```bash
python backend/app.py
```

You should see:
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
```

### Step 4: Test the API (30 seconds)

In a new terminal:

```bash
python test_backend_api.py
```

All tests should pass with ✅ marks.

### Step 5: Make Your First Prediction (30 seconds)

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

Expected response:
```json
{
    "prediction": "LOW",
    "confidence": 37.66
}
```

**🎉 You're done! The API is working!**

---

## 📖 Explore Further

### View the ML Pipeline
Open the Jupyter notebook to see all the analysis and model training:
```bash
jupyter notebook notebooks/01_EDA.ipynb
```

### Understand the API
Read the comprehensive documentation:
```bash
cat backend/README.md
```

### Integrate with Frontend
See frontend integration examples:
```bash
cat FRONTEND_INTEGRATION.md
```

### Full Project Details
See the complete project summary:
```bash
cat PROJECT_SUMMARY.md
```

---

## 🔧 API Quick Reference

### Health Check
```bash
curl http://localhost:5000/api/health
```

### Make Prediction (Python)
```python
import requests

data = {
    "Meal": "Lunch",
    "Canteen_Section": "A",
    "Food_Category": "Vegetables",
    "Day_of_Week": "Monday",
    "Month": "July",
    "Weekend_or_Weekday": "Weekday",
    "Unit_Price_per_kg": 3.5
}

response = requests.post('http://localhost:5000/api/predict', json=data)
print(response.json())
```

### Make Prediction (JavaScript)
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
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(data)
})
.then(r => r.json())
.then(d => console.log(d));
```

---

## 📊 Input Field Reference

| Field | Valid Values | Example |
|-------|--------------|---------|
| Meal | Breakfast, Lunch, Dinner | "Lunch" |
| Canteen_Section | A, B, C, D | "A" |
| Food_Category | Vegetables, Fruits, Dairy, Grains, Proteins | "Vegetables" |
| Day_of_Week | Monday - Sunday | "Monday" |
| Month | January - December | "July" |
| Weekend_or_Weekday | Weekday, Weekend | "Weekday" |
| Unit_Price_per_kg | 1.5 - 8.0 (numeric) | 3.5 |

---

## 🎯 What You Get

✅ **ML Pipeline**
- Complete exploratory data analysis
- Data preprocessing and feature engineering
- 3 trained models compared side-by-side
- Model explainability and feature importance
- Saved production model

✅ **REST API**
- Health check endpoint
- Waste level prediction endpoint
- Input validation
- Error handling
- CORS enabled for frontend

✅ **Documentation**
- API reference
- Integration examples
- Test suite
- Deployment guide

---

## 🚨 Troubleshooting

### API won't start
```bash
# Check if port 5000 is in use
netstat -ano | findstr :5000

# If needed, run on different port (edit app.py)
python backend/app.py  # Change port=5000 to another port
```

### Model not loading
```bash
# Verify model files exist
ls model/

# Output should show:
# model_features.json
# wastesense_model.joblib
```

### Import errors
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt -r backend/requirements.txt
```

### Tests failing
```bash
# Make sure API is NOT running in another terminal
# Then run tests
python test_backend_api.py
```

---

## 📞 Key Files

| File | Purpose |
|------|---------|
| `backend/app.py` | Flask API implementation |
| `notebooks/01_EDA.ipynb` | ML pipeline and analysis |
| `model/wastesense_model.joblib` | Trained model |
| `FRONTEND_INTEGRATION.md` | Frontend examples |
| `backend/README.md` | API documentation |

---

## 🎓 Learning Path

1. **Start:** Run Quick Start (this guide)
2. **Understand:** Read PROJECT_SUMMARY.md
3. **Explore:** Open notebooks/01_EDA.ipynb
4. **Learn API:** Read backend/README.md
5. **Build Frontend:** Use FRONTEND_INTEGRATION.md examples
6. **Deploy:** See deployment section in backend/README.md

---

## ✨ What's Next?

- **Build UI:** Create a web interface using React, Vue, or vanilla JavaScript
- **Add Features:** Enhance model with better features or algorithms
- **Deploy:** Put it on cloud (AWS, Heroku, Azure)
- **Monitor:** Track API usage and model performance
- **Improve:** Gather user feedback and iterate

---

**Happy coding! 🚀**

For detailed information, see the full documentation in this project.
