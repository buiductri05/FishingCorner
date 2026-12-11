from django.core.management.base import BaseCommand, CommandError
from firebase_admin import auth, firestore

from catalog.authentication import initial_profile
from catalog.firebase import app, db


@firestore.transactional
def save_role(transaction, ref, user, role):
    if ref.get(transaction=transaction).exists:
        transaction.update(ref, {"VaiTro": role})
    else:
        profile = initial_profile(user.uid, user.email, user.display_name)
        transaction.create(ref, {**profile, "VaiTro": role})


class Command(BaseCommand):
    help = "Gán vai trò cho một email đã có trong Firebase Authentication."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("role", choices=["admin", "user"])

    def handle(self, email, role, **options):
        try:
            user = auth.get_user_by_email(email, app=app())
        except auth.UserNotFoundError:
            raise CommandError("Chưa có email này trong Firebase Authentication.")
        store = db()
        save_role(store.transaction(), store.collection("NGUOIDUNG").document(user.uid), user, role)
        self.stdout.write(self.style.SUCCESS(f"{email} -> {role}"))
