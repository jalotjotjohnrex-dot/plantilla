# Plantilla LGU

This repository is a Flask-based web app for managing the Plantilla (employee roster) and job orders. The current backend is written in Python/Flask and uses MySQL for storage.

## New Frontend (React + Tailwind)
A modern frontend scaffold has been added in `frontend/` using Vite, React, and Tailwind CSS.

### Running the backend
1. Ensure your `.env` file is configured (DB credentials, SECRET_KEY, etc.)
2. Start the Flask server:

```bash
python app.py
```

### Running the frontend (development)
From the repository root:

```bash
cd frontend
npm install
npm run dev
```

This will start a dev server on `http://localhost:5173` and proxy `/api/*` requests to the Flask backend.

### Next steps
- Implement API endpoints in `app.py` under `/api/*` to support the React UI.
- Update React components in `frontend/src/pages/` to consume the API and render data.
- Remove server-side templates once the frontend is complete.
