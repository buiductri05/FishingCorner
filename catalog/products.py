import unicodedata

from django.utils import timezone
from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from rest_framework.exceptions import NotFound, ValidationError

from .firebase import db


def searchable(text):
    normalized = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(c for c in normalized if not unicodedata.combining(c))


def page(options):
    products = db().collection("SANPHAM")
    query = products.order_by("__name__")
    if not options["include_hidden"]:
        query = query.where(filter=FieldFilter("TrangThai", "==", True))
    if "category" in options:
        query = query.where(filter=FieldFilter("MaDanhMuc", "==", options["category"]))
    if "after" in options:
        query = query.start_after({"__name__": products.document(options["after"])})
    term = searchable(options["q"])
    limit = options["limit"]
    if not term:
        query = query.limit(limit + 1)
    results = []
    for doc in query.stream():
        row = doc.to_dict()
        if term in searchable(row["TenSanPham"]):
            if len(results) == limit:
                return {"results": results, "next": results[-1]["MaSanPham"]}
            results.append(row)
    return {"results": results, "next": None}


def read_specs(store, ref, transaction):
    query = store.collection("THONGSOKYTHUAT").where(filter=FieldFilter("MaSanPham", "==", ref.id))
    return list(query.stream(transaction=transaction))


@firestore.transactional
def _detail(transaction, store, ref, admin):
    snapshot = ref.get(transaction=transaction)
    row = snapshot.to_dict()
    if row is None or (not admin and not row["TrangThai"]):
        raise NotFound("Không tìm thấy sản phẩm.")
    row["ThongSoKyThuat"] = [s.to_dict() for s in read_specs(store, ref, transaction)]
    return row


def detail(product_id, admin):
    store = db()
    return _detail(store.transaction(read_only=True), store, store.collection("SANPHAM").document(product_id), admin)


@firestore.transactional
def _write(transaction, store, ref, method, fields, uid, create_if_absent):
    snapshot = ref.get(transaction=transaction)
    if create_if_absent and snapshot.exists:
        return
    if method != "POST" and not snapshot.exists:
        raise NotFound("Không tìm thấy sản phẩm.")
    row = snapshot.to_dict() or {}
    now = timezone.now()
    if method == "POST":
        row.update(MaSanPham=ref.id, MaNguoiDung=uid, NgayTao=now)
    incoming = dict(fields)
    specs = incoming.pop("ThongSoKyThuat", None)
    for key, collection in (("MaDanhMuc", "DANHMUC"), ("MaThuongHieu", "THUONGHIEU")):
        if key in incoming and not store.collection(collection).document(incoming[key]).get(transaction=transaction).exists:
            raise ValidationError({key: "Mã tham chiếu không tồn tại."})
    previous = [] if method == "POST" else read_specs(store, ref, transaction)
    if method == "DELETE" or specs is not None:
        for snapshot in previous:
            transaction.delete(snapshot.reference)
    if method == "DELETE":
        transaction.delete(ref)
        return
    row.update(incoming, NgayCapNhat=now)
    transaction.set(ref, row)
    if specs is None:
        saved_specs = [s.to_dict() for s in previous]
    else:
        saved_specs = []
        for spec in specs:
            child = store.collection("THONGSOKYTHUAT").document()
            data = {**spec, "MaThongSo": child.id, "MaSanPham": ref.id}
            transaction.create(child, data)
            saved_specs.append(data)
    return {**row, "ThongSoKyThuat": saved_specs}


def write(product_id, method, fields, uid, *, create_if_absent=False):
    store = db()
    ref = store.collection("SANPHAM").document(product_id)
    return _write(store.transaction(), store, ref, method, fields, uid, create_if_absent)
