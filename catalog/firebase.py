from threading import Lock

import firebase_admin
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from firebase_admin import credentials, firestore
from google.auth.credentials import AnonymousCredentials

_lock = Lock()
_app = None


class EmulatorCredential(credentials.Base):
    def get_credential(self):
        return AnonymousCredentials()


def app():
    global _app
    with _lock:
        if _app is None:
            if not settings.FIREBASE_PROJECT_ID:
                raise ImproperlyConfigured("Thiếu FIREBASE_PROJECT_ID.")
            credential = EmulatorCredential() if settings.AUTH_EMULATOR else None
            _app = firebase_admin.initialize_app(
                credential, {"projectId": settings.FIREBASE_PROJECT_ID}, name="fishing-corner"
            )
    return _app


def db():
    return firestore.client(app=app())
