# ComShop Management System

A computer shop management system built with Python and SQLite. It includes a Streamlit web interface and the original Tkinter desktop interface.

## Run the Streamlit app

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Open the local URL printed by Streamlit (usually `http://localhost:8501`).

## Run the desktop app

```powershell
python main.py
```

Default login for either interface:

- Username: `admin`
- Password: `admin123`

This is a prototype with a default administrator account; do not expose it publicly or use it for sensitive business data as-is.

## Test

```powershell
python -m unittest -v
```

The database is stored in `comshop.db` in the project folder and is shared by both interfaces.
