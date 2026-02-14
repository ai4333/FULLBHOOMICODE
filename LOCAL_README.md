# ⚡ LOCAL RESTART GUIDE

Since your environment is already set up, use this one-liner to **terminate any stuck process** and **restart the server** immediately:

### 🚀 Copy & Paste this in Terminal:
```bash
lsof -ti:5001 | xargs kill -9 && python3 app.py
```

### 📖 What this does:
1. `lsof -ti:5001 | xargs kill -9`: Clears the port **5001** so there are no "address already in use" errors.
2. `&& python3 app.py`: Starts the backend server immediately after cleanup.

### 🌐 Access the UI:
Once the command starts, go to:
**[http://127.0.0.1:5001](http://127.0.0.1:5001)**
