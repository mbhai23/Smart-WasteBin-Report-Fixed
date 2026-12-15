# Smart WasteBin – Streamlit deployment

This folder contains the deployment files extracted from the latest corrected project notebook.

## Deploy on Streamlit Community Cloud
1. Upload `app.py`, `backend.py`, and `requirements.txt` to the root of your GitHub repository.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Select **Create app** and choose repository `mbhai23/Smart-WasteBin`, branch `main`, and main file path `app.py`.
4. Click **Deploy**. Streamlit installs the dependency from `requirements.txt` and launches the app.

The notebook itself is not the deployed entry point. `app.py` imports the algorithm backend from `backend.py`.
