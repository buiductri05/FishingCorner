import requests
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from django.conf import settings
from firebase_admin import auth, firestore
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied, Throttled
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import products, serializers
from .authentication import AdminOrReadOnly, identify
from .errors import ServiceUnavailable
from .firebase import app, db


def validated(serializer, data, *, partial=False):
    payload = serializer(data=data, partial=partial)
    payload.is_valid(raise_exception=True)
    return payload.validated_data


@extend_schema_view(post=extend_schema(request=serializers.Login, responses=serializers.LoginResult, auth=[]))
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        credentials = validated(serializers.Login, request.data)
        base = "https://identitytoolkit.googleapis.com"
        if settings.AUTH_EMULATOR:
            base = f"http://{settings.AUTH_EMULATOR}/identitytoolkit.googleapis.com"
        if not settings.FIREBASE_WEB_API_KEY:
            raise ServiceUnavailable("Thiếu cấu hình Firebase Web API key.")
        try:
            result = requests.post(
                f"{base}/v1/accounts:signInWithPassword",
                params={"key": settings.FIREBASE_WEB_API_KEY},
                json={**credentials, "returnSecureToken": True}, timeout=10,
            )
            reply = result.json()
        except (requests.RequestException, ValueError):
            raise ServiceUnavailable()
        if not result.ok:
            reason = reply.get("error", {}).get("message", "").split(" : ")[0]
            if reason in {"INVALID_LOGIN_CREDENTIALS", "EMAIL_NOT_FOUND", "INVALID_PASSWORD", "USER_DISABLED"}:
                return Response({"detail": "Email, mật khẩu hoặc trạng thái tài khoản không hợp lệ."}, status=401)
            if result.status_code == 429 or reason == "TOO_MANY_ATTEMPTS_TRY_LATER":
                raise Throttled()
            raise ServiceUnavailable()
        try:
            member = identify(reply["idToken"])
        except AuthenticationFailed as error:
            return Response({"detail": error.detail}, status=401)
        return Response(
            {"idToken": reply["idToken"], "expiresIn": int(reply["expiresIn"]), "user": member.profile},
            headers={"Cache-Control": "no-store"},
        )


@extend_schema_view(post=extend_schema(request=None, responses={204: None}))
class LogoutView(APIView):
    def post(self, request):
        auth.revoke_refresh_tokens(request.user.uid, app=app())
        # Firebase auth_time has second precision. Also cover logins from the revocation second.
        db().collection("NGUOIDUNG").document(request.user.uid).update({"ThuHoiLuc": firestore.SERVER_TIMESTAMP})
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(get=extend_schema(responses=serializers.Profile))
class MeView(APIView):
    def get(self, request):
        return Response(request.user.profile, headers={"Cache-Control": "no-store"})


class LookupView(APIView):
    permission_classes = [AdminOrReadOnly]

    def get(self, request):
        rows = [doc.to_dict() for doc in db().collection(self.collection).stream()]
        return Response(sorted(rows, key=lambda row: row[self.name_key].casefold()))

    def post(self, request):
        fields = validated(self.serializer, request.data)
        ref = db().collection(self.collection).document()
        row = {self.id_key: ref.id, **fields}
        ref.create(row)
        return Response(row, status=status.HTTP_201_CREATED)


@extend_schema_view(
    get=extend_schema(auth=[{"FirebaseBearer": []}, {}], responses=serializers.CategoryResult(many=True)),
    post=extend_schema(description="Chỉ quản trị viên được tạo danh mục.", request=serializers.Category, responses={201: serializers.CategoryResult}),
)
class CategoryView(LookupView):
    collection = "DANHMUC"
    id_key = "MaDanhMuc"
    name_key = "TenDanhMuc"
    serializer = serializers.Category


@extend_schema_view(
    get=extend_schema(auth=[{"FirebaseBearer": []}, {}], responses=serializers.BrandResult(many=True)),
    post=extend_schema(description="Chỉ quản trị viên được tạo thương hiệu.", request=serializers.Brand, responses={201: serializers.BrandResult}),
)
class BrandView(LookupView):
    collection = "THUONGHIEU"
    id_key = "MaThuongHieu"
    name_key = "TenThuongHieu"
    serializer = serializers.Brand


@extend_schema_view(
    get=extend_schema(description="Khách xem sản phẩm đang hiển thị. Quản trị viên có thể dùng include_hidden=true.", auth=[{"FirebaseBearer": []}, {}], parameters=[serializers.ProductQuery], responses=serializers.ProductPage),
    post=extend_schema(description="Chỉ quản trị viên được tạo sản phẩm.", request=serializers.Product, responses={201: serializers.ProductResult}),
)
class ProductsView(APIView):
    permission_classes = [AdminOrReadOnly]

    def get(self, request):
        options = validated(serializers.ProductQuery, request.query_params)
        if options["include_hidden"] and not (request.user and request.user.is_admin):
            raise PermissionDenied("Chỉ quản trị viên được xem sản phẩm ẩn.")
        return Response(products.page(options))

    def post(self, request):
        fields = validated(serializers.Product, request.data)
        return Response(products.write(None, "POST", fields, request.user.uid), status=status.HTTP_201_CREATED)


@extend_schema_view(
    get=extend_schema(description="Khách xem sản phẩm đang hiển thị. Quản trị viên xem được cả sản phẩm ẩn.", auth=[{"FirebaseBearer": []}, {}], responses=serializers.ProductResult),
    put=extend_schema(description="Chỉ quản trị viên được thay thế sản phẩm.", request=serializers.Product, responses=serializers.ProductResult),
    patch=extend_schema(description="Chỉ quản trị viên được cập nhật sản phẩm.", request=serializers.Product, responses=serializers.ProductResult),
    delete=extend_schema(description="Chỉ quản trị viên được xóa sản phẩm.", responses={204: None}),
)
class ProductDetailView(APIView):
    permission_classes = [AdminOrReadOnly]

    def get(self, request, product_id):
        return Response(products.detail(product_id, request.user and request.user.is_admin))

    def put(self, request, product_id):
        fields = validated(serializers.Product, request.data)
        return Response(products.write(product_id, "PUT", fields, request.user.uid))

    def patch(self, request, product_id):
        fields = validated(serializers.Product, request.data, partial=True)
        return Response(products.write(product_id, "PATCH", fields, request.user.uid))

    def delete(self, request, product_id):
        products.write(product_id, "DELETE", {}, request.user.uid)
        return Response(status=status.HTTP_204_NO_CONTENT)
