import logging

from firebase_admin.exceptions import FirebaseError
from google.api_core.exceptions import GoogleAPICallError, RetryError
from google.auth.exceptions import GoogleAuthError
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class ServiceUnavailable(APIException):
    status_code = 503
    default_detail = "Không thể kết nối dịch vụ Firebase."


def api_exception_handler(exc, context):
    if isinstance(exc, (GoogleAPICallError, GoogleAuthError, RetryError, FirebaseError)):
        logger.warning("Firebase request failed (%s)", type(exc).__name__)
        exc = ServiceUnavailable()
    return exception_handler(exc, context)
