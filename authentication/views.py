import json
import logging

import httpx
from supabase import AuthError

from django.shortcuts import render
from django.http import JsonResponse
from core.decorators import anonymous_required
from django.views.decorators.http import require_POST
from core.auth import verify_token

logger = logging.getLogger(__name__)

@anonymous_required
def login_view(request):

    return render(

        request,

        "authentication/login.html",

    )

@anonymous_required
def signup_view(request):

    return render(

        request,

        "authentication/signup.html",

    )



def session_view(request):
    return JsonResponse(
        {
            "authenticated": request.user_id is not None,
            "user_id": request.user_id,
            "email": request.email,
            "role": request.role,
        }
    )

@require_POST
def create_session(request):

    if request.content_type != "application/json":
        return JsonResponse(
            {"success": False, "message": "Expected a JSON request."},
            status=400,
        )

    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"success": False, "message": "Invalid JSON request body."},
            status=400,
        )

    if not isinstance(body, dict):
        return JsonResponse(
            {"success": False, "message": "Invalid request body."},
            status=400,
        )

    access_token = body.get("access_token")
    if not isinstance(access_token, str) or not access_token.strip():
        return JsonResponse(
            {"success": False, "message": "Access token missing."},
            status=400,
        )

    try:
        user = verify_token(access_token)
    except (AuthError, httpx.HTTPError):
        logger.exception("Supabase access-token verification failed.")
        return JsonResponse(
            {"success": False, "message": "Unable to verify access token."},
            status=503,
        )

    if user is None:
        return JsonResponse(
            {"success": False, "message": "Invalid access token."},
            status=401,
        )

    request.session.cycle_key()
    request.session["user"] = {
        "id": str(user.id),
        "email": user.email,
    }
    request.session["access_token"] = access_token

    return JsonResponse(
        {
            "success": True,
            "user": {
                "id": str(user.id),
                "email": user.email,
            },
        }
    )


@require_POST
def logout_view(request):

    request.session.flush()

    response = JsonResponse({

        "success": True,

    })

    return response

def oauth_callback(request):

    return render(

        request,

        "authentication/oauth_callback.html",

    )

def forgot_password_view(request):

    return render(

        request,

        "authentication/forgot_password.html",

    )


def reset_password_view(request):

    return render(

        request,

        "authentication/reset_password.html",

    )