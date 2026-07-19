# Student Performance Prediction App

Full-stack demo that predicts a student exam score from study habits.

- **Frontend:** React + Vite + React Router + Recharts
- **Backend:** FastAPI (MVC-style) + JWT + SQLite + Uvicorn
- **ML pipeline:** cleaning/feature selection → model → train/save artifact

## Project structure

```text
my-react-app/
├── src/                      # React app
│   ├── api/                  # API client
│   ├── components/           # Shared UI
│   ├── context/              # Auth state (JWT in localStorage)
│   └── pages/                # Login, Home (questionnaire), Result dashboard
└── backend/
    ├── app/                  # FastAPI MVC layers
    │   ├── models/
    │   ├── schemas/
    │   ├── routes/
    │   └── services/
    ├── ml_pipeline/
    │   ├── cleaning_features.py
    │   ├── model.py
    │   ├── train_model.py
    │   ├── data/
    │   └── artifacts/
    └── tests/
```

## Pages

1. **Login / Register** – JWT authentication
2. **Home** – questionnaire + dummy factor chart
3. **Result dashboard** – predicted score, category, remark, history

## Dirty Excel upload and cleaning

The Home page supports batch prediction from `.xlsx`, `.csv`, `.json`, and
`.tsv` files.

1. Download the prepared 50-row dirty dataset in any of the four available
   formats: Excel, CSV, JSON, or TSV.
2. Upload that file, or upload your own file with these columns:
   - `Study Hours`
   - `Attendance %`
   - `Previous Score`
   - `Sleep Hours`
   - `Assignments`
3. The backend converts invalid text to missing values, fills missing values
   with each column's median, clips numbers to valid ranges, and predicts every
   cleaned row.
4. The Result page displays the cleaned values and predictions. Use
   **Download cleaned CSV** to save the result.

The sample files are stored under `backend/ml_pipeline/data/` as
`dirty_students.xlsx`, `dirty_students.csv`, `dirty_students.json`, and
`dirty_students.tsv`. They can be regenerated with:

```bash
cd backend
python -m ml_pipeline.generate_dirty_dataset
```

## Demo credentials

- Email: `demo@student.com`
- Password: `demo123`

The demo user is created automatically when the API starts.

## Backend setup

```bash
cd backend
python -m venv .venv

# Windows
.\.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python -m ml_pipeline.train_model
uvicorn app.main:app --reload --port 8000
```

Optional environment values are listed in [`backend/.env.example`](backend/.env.example).

API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Main API routes

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/api/health` | No | Health check |
| POST | `/api/auth/register` | No | Create account |
| POST | `/api/auth/login` | No | Get JWT access token |
| GET | `/api/auth/me` | Yes | Current user |
| POST | `/api/predict` | Yes | Predict + save record |
| POST | `/api/predict/upload` | Yes | Clean Excel/CSV/JSON/TSV and batch predict |
| GET | `/api/predictions` | Yes | Prediction history |

### Prediction input fields

- `study_hours` (0–16)
- `attendance` (0–100)
- `previous_score` (0–100)
- `sleep_hours` (0–14)
- `assignments_completed` (0–20)

## Frontend setup

In a second terminal:

```bash
cd my-react-app
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

Vite proxies `/api` requests to `http://127.0.0.1:8000`.

To point the frontend at another API URL:

```bash
# .env
VITE_API_URL=http://127.0.0.1:8000/api
```

## ML pipeline

Three folders/modules under `backend/ml_pipeline`:

1. **`cleaning_features.py`** – clean values, clip ranges, select features
2. **`model.py`** – LinearRegression pipeline + score categories
3. **`train_model.py`** – train on sample CSV and save `artifacts/model.joblib`

Retrain:

```bash
cd backend
python -m ml_pipeline.train_model
```

Categories:

- `Excellent` (>= 85)
- `Good` (>= 70)
- `Average` (>= 55)
- `Needs_Improvement` (< 55)

## Tests and checks

```bash
# Backend
cd backend
python -m pytest tests -q

# Frontend
cd ..
npm run lint
npm run build
```

## Notes

- JWT tokens are stored in browser `localStorage` for this student demo.
- SQLite database file is created at `backend/student_performance.db`.
- Prediction history is tracked per authenticated user.
