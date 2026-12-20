from supabase import AuthApiError

from core.supabase import auth_client


def extract_token(request):
    """
    Extract access token from:
    1. Authorization header
    2. HttpOnly cookie
    """

    auth_header = request.headers.get("Authorization")

    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ")[1]

    return request.COOKIES.get("access_token")


def verify_token(access_token):
    """
    Verify a Supabase access token and return the user.
    """

    try:
        response = auth_client.auth.get_user(access_token)
    except AuthApiError as error:
        if error.status == 401:
            return None
        raise

    return response.user


def authenticate_request(request):

    token = extract_token(request)

    if not token:
        return None

    return verify_token(token)