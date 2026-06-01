from rest_framework.views import exception_handler
from rest_framework.exceptions import AuthenticationFailed, NotAuthenticated
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        # Ensure 401 for all auth failures (DRF sometimes returns 403 without WWW-Authenticate)
        if isinstance(exc, (AuthenticationFailed, NotAuthenticated)):
            response.status_code = 401
            response['WWW-Authenticate'] = 'Bearer'

        # Normalize error shape
        if not isinstance(response.data, dict):
            response.data = {'detail': response.data}

    return response
