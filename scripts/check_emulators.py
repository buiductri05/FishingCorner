"""Run the Postman collection against a temporary local Django HTTP server."""
import os
import shutil
import subprocess
import sys
from pathlib import Path
from threading import Thread
from wsgiref.simple_server import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "fishing_corner.settings")

from django.conf import settings
from django.core.management import call_command
from django.core.wsgi import get_wsgi_application


def main():
    application = get_wsgi_application()
    if not (settings.AUTH_EMULATOR and settings.STORE_EMULATOR):
        raise SystemExit("Cần khởi động cả hai emulator trước khi kiểm thử.")
    newman = shutil.which("newman.cmd" if os.name == "nt" else "newman")
    if not newman:
        raise SystemExit("Không tìm thấy Newman trong PATH.")
    call_command("seed_demo")
    with make_server("127.0.0.1", 0, application) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            subprocess.run([
                newman, "run", str(ROOT / "postman/FishingCorner.postman_collection.json"),
                "-e", str(ROOT / "postman/Local.postman_environment.json"),
                "--env-var", f"baseUrl=http://127.0.0.1:{server.server_port}",
                "--timeout-request", "15000", "--bail", "--color", "off",
            ], check=True)
        finally:
            server.shutdown()
            worker.join()
    from catalog.firebase import db

    store = db()
    for spec in store.collection("THONGSOKYTHUAT").stream():
        if not store.collection("SANPHAM").document(spec.get("MaSanPham")).get().exists:
            raise SystemExit(f"Thông số mồ côi: {spec.id}")
    print("Đã kiểm tra liên kết của toàn bộ thông số trong emulator.")


if __name__ == "__main__":
    main()
