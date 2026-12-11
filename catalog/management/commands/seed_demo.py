from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from firebase_admin import auth
from google.api_core.exceptions import AlreadyExists

from catalog.firebase import app, db
from catalog.products import write


class Command(BaseCommand):
    help = "Tạo hai tài khoản và dữ liệu mẫu trong Firebase Emulator."

    def handle(self, **options):
        if not (settings.AUTH_EMULATOR and settings.STORE_EMULATOR and settings.FIREBASE_PROJECT_ID.startswith("demo-")):
            raise CommandError("seed_demo chỉ chạy với project demo trên hai emulator.")
        store = db()
        for role, name in [("admin", "Quản trị Fishing Corner"), ("user", "Khách Fishing Corner")]:
            email = f"{role}@fishing.example"
            try:
                auth.create_user(email=email, password="FishingDemo123!", display_name=name, app=app())
            except auth.EmailAlreadyExistsError:
                pass
            call_command("set_role", email, role)
        for group, key, row in [
            ("DANHMUC", "can-cau", {"MaDanhMuc": "can-cau", "TenDanhMuc": "Cần câu", "MoTa": "Cần câu nước ngọt"}),
            ("THUONGHIEU", "song-viet", {"MaThuongHieu": "song-viet", "TenThuongHieu": "Sông Việt",
                                         "QuocGia": "Việt Nam", "MoTa": "Thương hiệu minh họa"}),
        ]:
            try:
                store.collection(group).document(key).create(row)
            except AlreadyExists:
                pass
        uid = auth.get_user_by_email("admin@fishing.example", app=app()).uid
        write("can-carbon-240", "POST", {
            "TenSanPham": "Cần câu carbon 2,4 m", "Gia": 350000, "MaDanhMuc": "can-cau",
            "MaThuongHieu": "song-viet", "HinhAnh": "", "MoTa": "Cần hai khúc cho người mới.",
            "TrangThai": True, "ThongSoKyThuat": [{"TenThongSo": "Chiều dài", "GiaTri": "2.4", "DonVi": "m"}],
        }, uid, create_if_absent=True)
        self.stdout.write(self.style.SUCCESS("Dữ liệu mẫu đã sẵn sàng."))
