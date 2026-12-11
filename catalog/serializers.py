from rest_framework import serializers


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, dict):
            extra = data.keys() - self.fields.keys()
            if extra:
                raise serializers.ValidationError({key: "Trường không được phép." for key in extra})
        return super().to_internal_value(data)


class DocumentId(serializers.RegexField):
    def __init__(self, **kwargs):
        super().__init__(r"\A(?!__.*__\Z)[A-Za-z0-9_-]+\Z", max_length=128, **kwargs)


class Category(StrictSerializer):
    TenDanhMuc = serializers.CharField(max_length=120)
    MoTa = serializers.CharField(max_length=2000, allow_blank=True, default="")


class Brand(StrictSerializer):
    TenThuongHieu = serializers.CharField(max_length=120)
    QuocGia = serializers.CharField(max_length=100)
    MoTa = serializers.CharField(max_length=2000, allow_blank=True, default="")


class Specification(StrictSerializer):
    TenThongSo = serializers.CharField(max_length=100)
    GiaTri = serializers.CharField(max_length=200)
    DonVi = serializers.CharField(max_length=40, allow_blank=True, default="")


class Product(StrictSerializer):
    MaDanhMuc = DocumentId()
    MaThuongHieu = DocumentId()
    TenSanPham = serializers.CharField(max_length=200)
    Gia = serializers.IntegerField(min_value=0, max_value=9_999_999_999)
    HinhAnh = serializers.URLField(max_length=2048, allow_blank=True, default="")
    MoTa = serializers.CharField(max_length=4000, allow_blank=True, default="")
    TrangThai = serializers.BooleanField(default=True)
    ThongSoKyThuat = Specification(many=True, max_length=50, default=list)

    def validate_ThongSoKyThuat(self, value):
        # PATCH replaces each submitted specification in full, including under partial=True.
        for spec in value:
            if not spec.get("TenThongSo") or not spec.get("GiaTri"):
                raise serializers.ValidationError("Mỗi thông số cần TenThongSo và GiaTri.")
            spec.setdefault("DonVi", "")
        return value


class ProductQuery(StrictSerializer):
    q = serializers.CharField(max_length=200, allow_blank=True, default="")
    category = DocumentId(required=False)
    after = DocumentId(required=False)
    limit = serializers.IntegerField(min_value=1, max_value=100, default=20)
    include_hidden = serializers.BooleanField(default=False)


class Login(StrictSerializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(trim_whitespace=False, max_length=4096)


class Profile(serializers.Serializer):
    MaNguoiDung = serializers.CharField()
    HoTen = serializers.CharField()
    Email = serializers.EmailField()
    VaiTro = serializers.ChoiceField(choices=["user", "admin"])
    TrangThai = serializers.BooleanField()
    NgayTao = serializers.DateTimeField()


class LoginResult(serializers.Serializer):
    idToken = serializers.CharField()
    expiresIn = serializers.IntegerField()
    user = Profile()


class CategoryResult(Category):
    MaDanhMuc = serializers.CharField()


class BrandResult(Brand):
    MaThuongHieu = serializers.CharField()


class SpecificationResult(Specification):
    MaThongSo = serializers.CharField()
    MaSanPham = serializers.CharField()


class ProductResult(Product):
    MaSanPham = serializers.CharField()
    MaNguoiDung = serializers.CharField()
    NgayTao = serializers.DateTimeField()
    NgayCapNhat = serializers.DateTimeField()
    ThongSoKyThuat = SpecificationResult(many=True)


class ProductPage(serializers.Serializer):
    results = ProductResult(many=True)
    next = serializers.CharField(allow_null=True)
