import os
import socket

from smartsave import create_app

app = create_app(os.environ.get("FLASK_ENV", "development"))


def _get_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5000))
    if host == "0.0.0.0":
        lan_ip = _get_lan_ip()
        print(f" * SmartSave Mobile/Tablet LAN URL: http://{lan_ip}:{port}")
    app.run(host=host, port=port, debug=True)
