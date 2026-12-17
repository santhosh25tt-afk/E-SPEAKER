# E-SPEAKER

Flask + Flask-SocketIO starter app for shared listening rooms.

## Deploy on Render
1. Push these files to a GitHub repository.
2. In Render, create **New + → Web Service** and connect the repository.
3. Runtime: Python. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn --worker-class gthread --threads 100 --bind 0.0.0.0:$PORT app:app`
5. Deploy and open the Render URL.

Notes:
- Rooms are stored in memory and disappear when the service restarts.
- This starter is intended for testing; production multi-instance hosting needs shared storage/message queue.
- Free hosting may sleep or have usage limits.
- Audio URLs must be direct audio-file URLs. YouTube/Spotify page URLs are not supported.
