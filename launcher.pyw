import subprocess
import sys
import os

os.chdir(os.path.dirname(os.path.abspath(__file__)))

subprocess.Popen(
    ["pythonw", "-m", "streamlit", "run", "main_app.py",
     "--server.port", "9000", "--server.headless", "true"],
    creationflags=0x08000000,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    stdin=subprocess.DEVNULL
)