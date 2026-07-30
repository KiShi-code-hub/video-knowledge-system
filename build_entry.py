import os
import sys
import threading
import webbrowser

if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
    os.chdir(BASE_DIR)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    os.chdir(BASE_DIR)

from streamlit.web import cli as stcli


def main():
    port = 9000
    addr = "localhost"

    threading.Timer(3.0, lambda: webbrowser.open(f"http://{addr}:{port}")).start()

    sys.argv = [
        "streamlit", "run",
        os.path.join(BASE_DIR, "main_app.py"),
        "--server.port", str(port),
        "--server.address", addr,
        "--server.headless", "true",
        "--global.developmentMode", "false",
        "--browser.serverAddress", addr,
        "--browser.gatherUsageStats", "false",
    ]
    sys.exit(stcli.main())


if __name__ == "__main__":
    main()