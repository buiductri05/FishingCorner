from dataclasses import dataclass

from django.utils import timezone
from firebase_admin import auth, firestore
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework.permissions import BasePermission, SAFE_METHODS

from .firebase import app, db


@dataclass
class Member:
    uid: str
    profile: dict
    is_authenticated = True

    @property
    def is_admin(self):
        return self.profile.get("VaiTro") == "admin"


def initial_profile(uid, email, name):
    return {"MaNguoiDung": uid, "HoTen": name or email, "Email": email,
            "VaiTro": "user", "TrangThai": True, "NgayTao": timezone.now()}


@firestore.transactional
def get_or_create_profile(transaction, ref, claims):
    snapshot = ref.get(transaction=transaction)
    if snapshot.exists:
        return snapshot.to_dict()
    profile = initial_profile(ref.id, claims.get("email", ""), claims.get("name", ""))
    transaction.create(ref, profile)
    return profile


def identify(token):
    try:
        claims = auth.verify_id_token(token, app=app(), check_revoked=True)
    except auth.CertificateFetchError:
        raise
    except (auth.InvalidIdTokenError, auth.UserDisabledError, auth.UserNotFoundError, ValueError):
        raise AuthenticationFailed("Token không hợp lệ, đã hết hạn hoặc đã bị thu hồi.")
    store = db()
    ref = store.collection("NGUOIDUNG").document(claims["uid"])
    profile = get_or_create_profile(store.transaction(), ref, claims)
    if not profile.get("TrangThai"):
        raise PermissionDenied("Tài khoản đã bị khóa.")
    cutoff = profile.pop("ThuHoiLuc", None)
    if cutoff is not None and claims["auth_time"] <= int(cutoff.timestamp()):
        raise AuthenticationFailed("Phiên đã kết thúc. Vui lòng đăng nhập lại.")
    return Member(ref.id, profile)


class FirebaseAuthentication(BaseAuthentication):
    def authenticate_header(self, request):
        return "Bearer"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if len(parts) != 2 or parts[0].lower() != b"bearer":
            raise AuthenticationFailed("Cần dùng Authorization: Bearer <ID token>.")
        try:
            token = parts[1].decode("ascii")
        except UnicodeDecodeError:
            raise AuthenticationFailed("Token không hợp lệ.")
        return identify(token), token


class AdminOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or bool(request.user and request.user.is_admin)
