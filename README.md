# Smart Long Weekend & Holiday Planner

A third-year engineering mini-project that analyzes a full annual calendar, detects natural long weekends, suggests optimal leave days to bridge holidays, and uses a Scikit-learn **Random Forest Classifier** to categorize recommendations.

---

## Architecture (MVVM + Services)

- **View (`frontend/`)**: Separate Bootstrap 5 + HTML/CSS/JavaScript web interface (`dashboard.html`, `settings.html`, `calendar.html`, `recommendations.html`, `festivals.html`). Communicates with Flask strictly over HTTP JSON (`js/api.js`).
- **ViewModel (`backend/viewmodel/holiday_viewmodel.py`)**: Validates requests from Flask, orchestrates backend services, and formats display-ready JSON.
- **Models & Data (`backend/models/`, `backend/data/`)**:
  - `festivals.csv`: Verified 2027 holiday notifications for **Karnataka** (`DPAR 12 HHL 2026`), **Andhra Pradesh** (`G.O.Rt.No.2231`), **Tamil Nadu** (`G.O.Ms.No.613`), and **Kerala** (`G.O.(P) No.22/2026/GAD`). For years without an official circular (e.g., `2028`), the planner shows only weekly/Saturday holidays and notifies the user that official festival holidays have not yet been received. Restricted and local holidays are labelled separately and **not** treated as automatic public holidays unless opted in.
  - `training_data.csv`: **150 explicitly documented synthetic labelled samples** used to train the Random Forest classifier (does not represent real user behavioral logs).
- **Services (`backend/services/`)**:
  - `calendar_service.py`: Generates 365/366-day annual calendars and applies regular weekly offs + all 5 Saturday rules (`all`, `odd`, `even`, `none`, `custom`).
  - `holiday_service.py`: Loads/updates `festivals.csv`, merges holidays without duplicate counting when festivals coincide with weekly offs, and computes annual statistics.
  - `recommendation_service.py`: Pure Python date/sliding-window logic to find consecutive breaks and leave-bridged long weekends.
  - `ml_service.py` + `preprocessing/prepare_data.py`: Trains, evaluates, and runs the Random Forest Classifier (`Highly Recommended`, `Moderately Recommended`, `Less Recommended`).

---

## Folder Structure

```text
SMART_LONG_WEEKEND_HOLIDAY_PLANNER/
├── frontend/
│   ├── index.html
│   ├── pages/
│   │   ├── dashboard.html
│   │   ├── settings.html
│   │   ├── calendar.html
│   │   ├── recommendations.html
│   │   └── festivals.html
│   ├── css/style.css
│   ├── js/
│   │   ├── api.js
│   │   ├── app.js
│   │   ├── settings.js
│   │   ├── calendar.js
│   │   └── recommendations.js
│   └── assets/
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── data/
│   │   ├── festivals.csv
│   │   └── training_data.csv
│   ├── models/
│   │   ├── holiday.py
│   │   ├── recommendation_model.py
│   │   └── random_forest_model.joblib
│   ├── preprocessing/prepare_data.py
│   ├── services/
│   │   ├── calendar_service.py
│   │   ├── holiday_service.py
│   │   ├── recommendation_service.py
│   │   └── ml_service.py
│   ├── viewmodel/holiday_viewmodel.py
│   └── tests/test_calendar.py
└── README.md
```

---

## How to Run Locally

### 1. Install Dependencies
```powershell
cd C:\SMART_LONG_WEEKEND_HOLIDAY_PLANNER\backend
pip install -r requirements.txt
```

### 2. Run Unit & API Tests
```powershell
cd C:\SMART_LONG_WEEKEND_HOLIDAY_PLANNER\backend
pytest -v
```

### 3. Start the Flask Backend (Terminal 1)
```powershell
cd C:\SMART_LONG_WEEKEND_HOLIDAY_PLANNER\backend
python app.py
```
Backend runs at `http://127.0.0.1:5000`.

### 4. Open the Frontend (Terminal 2)
```powershell
cd C:\SMART_LONG_WEEKEND_HOLIDAY_PLANNER\frontend
python -m http.server 8000
```
Open `http://127.0.0.1:8000/pages/dashboard.html` in your browser.
