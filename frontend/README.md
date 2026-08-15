# WasteSense AI Frontend - Quick Start Guide

## ⚡ Start in 30 Seconds

### Step 1: Start Flask Backend (Terminal 1)

```powershell
cd "g:\Machine Learning\New ML\WasteSense-AI"
python backend\app.py
```

You should see:
```
✓ Model loaded from: ...
✓ Features loaded from: ...
======================================================================
WasteSense AI Flask Backend API
======================================================================
Running on http://127.0.0.1:5000
```

### Step 2: Open Frontend (No Second Terminal Needed!)

**Easiest Way:** Just open this file in your browser:
```
g:\Machine Learning\New ML\WasteSense-AI\frontend\index.html
```

Double-click the file, it will open in your default browser.

---

## 🚀 Alternative Methods to Open Frontend

### Method A: Python HTTP Server (Recommended)

```powershell
cd "g:\Machine Learning\New ML\WasteSense-AI\frontend"
python -m http.server 8000
```

Then open: `http://localhost:8000`

### Method B: VS Code Live Server

1. Right-click `frontend/index.html` in VS Code
2. Select "Open with Live Server"
3. Browser opens automatically

### Method C: Browser File Menu

1. Open your browser
2. Press `Ctrl+O` (or File → Open)
3. Navigate to `g:\Machine Learning\New ML\WasteSense-AI\frontend\index.html`
4. Click Open

---

## ✅ Verify Everything Works

### 1. Page loads and shows:
- ✅ WasteSense AI header with logo
- ✅ Navigation buttons (Dashboard, Analytics, Analyze Waste, History)
- ✅ Dashboard cards with numbers
- ✅ 4 charts showing placeholder data
- ✅ Form with 7 input fields

### 2. Test a Prediction

1. Fill the form:
   - Meal: Lunch
   - Section: A
   - Category: Vegetables
   - Day: Monday
   - Month: July
   - Type: Weekday
   - Price: 3.5

2. Click "🔍 ANALYZE WASTE"

3. You should see:
   - Loading spinner (2-3 seconds)
   - Prediction result (LOW/MODERATE/HIGH)
   - Confidence percentage
   - Entry appears in History

### 3. Check History

- Scroll down to "History" section
- Should show your prediction in the table
- Click "🔍 Clear History" to remove all

---

## 🎯 What You Can Do Now

✅ **View Analytics** - See 4 charts with waste data patterns
✅ **Make Predictions** - Enter waste details and get ML predictions
✅ **View History** - See all past predictions
✅ **Responsive Design** - Works on phone, tablet, desktop
✅ **Real API** - Connected to Flask backend (not fake data!)

---

## 📱 Test on Mobile

Open on phone/tablet:
1. Make sure Flask server is running on your computer
2. Find your computer's IP: `ipconfig` in PowerShell
3. On phone: `http://<YOUR_IP>:5000` for API
4. Frontend works on local file:// protocol

Or use USB debugging if you have adb installed.

---

## 🐛 Troubleshooting

**Q: "Cannot connect to API" error?**
- A: Make sure Flask backend is running: `python backend\app.py`

**Q: "Charts not showing"?**
- A: Chart.js needs internet (CDN). Check your connection.

**Q: "History not saving"?**
- A: Refresh page - history should persist. LocalStorage requires file to be on server or localhost (not file://).

**Q: Form looks weird on mobile?**
- A: Refresh and try landscape mode for better view.

**Q: Port 5000 already in use?**
- A: Another Flask instance is running. Kill it: `taskkill /F /IM python.exe` or change port in backend/app.py

---

## 📁 Frontend Files

| File | Purpose |
|------|---------|
| `index.html` | Page structure & layout |
| `style.css` | Styling & responsive design |
| `script.js` | Charts, forms, API calls |

All files are in: `g:\Machine Learning\New ML\WasteSense-AI\frontend\`

---

## 🔌 API Connection

Frontend automatically connects to: `http://127.0.0.1:5000/api/predict`

No configuration needed!

---

## 📚 Learn More

- See `STEP17_FRONTEND_GUIDE.md` for complete documentation
- See `backend/README.md` for API details
- See `FRONTEND_INTEGRATION.md` for integration examples

---

## ✨ Features at a Glance

| Feature | Status |
|---------|--------|
| Dashboard with 4 cards | ✅ Working |
| 4 interactive charts | ✅ Working |
| 7-field prediction form | ✅ Working |
| Real API predictions | ✅ Connected |
| Result display | ✅ Color-coded |
| History table | ✅ localStorage |
| Mobile responsive | ✅ Full support |
| Error handling | ✅ User-friendly |

---

**That's it! Your WasteSense AI dashboard is ready to use! 🎉**
