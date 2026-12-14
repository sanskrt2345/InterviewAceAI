# InterviewAce AI

Needs Python 3.10+ and Node.js 20+.

## Windows
Double-click `start.bat`, wait for both windows to finish installing, then open http://localhost:5173

## Manual (two terminals)

Terminal 1:

    cd backend
    python -m venv venv
    venv\Scripts\activate        (macOS/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    uvicorn main:app --reload

Terminal 2:

    cd frontend
    npm install
    npm run dev

API details and scoring rules: `backend/README.md` (its React section is already done in `frontend/`).

## Frontend files
| File | Purpose |
|---|---|
| `src/App.jsx` | Setup, interview, report and history screens |
| `src/api.js` | All backend calls |
| `src/styles.css` | Design |
| `src/main.jsx`, `index.html`, `vite.config.js`, `package.json` | Vite setup |
