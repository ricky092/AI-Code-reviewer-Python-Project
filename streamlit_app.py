# Entry point for Streamlit Cloud deployment.
# Streamlit Cloud looks for streamlit_app.py at the repo root.
import runpy, os, sys

sys.path.insert(0, os.path.dirname(__file__))
runpy.run_path(os.path.join(os.path.dirname(__file__), "ui", "streamlit_app.py"), run_name="__main__")
