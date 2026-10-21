# AI Attendance System Frontend

React + Vite frontend for the AI Attendance System API.

## Run locally

From this directory:

```powershell
npm install
npm run dev
```

Open the URL printed by Vite, normally `http://localhost:5173`.

The frontend expects the FastAPI backend at `http://127.0.0.1:8000`. To override it, copy `.env.example` to `.env` and change `VITE_API_URL`.

## Included screens

- Dashboard with student and attendance statistics
- Browser-camera attendance recognition
- Student registration with image upload
- Registered-student table and attendance history

The UI calls the real FastAPI endpoints; it does not use mock attendance data.
