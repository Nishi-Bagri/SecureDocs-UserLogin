from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework import viewsets
from rest_framework.parsers import MultiPartParser, FormParser
from django.contrib.auth import get_user_model
from rest_framework.permissions import AllowAny
from django.db import transaction
import re
from .models import PasswordResetToken, EmailOTP
from .utils import send_otp_email,send_reset_email
from rest_framework.permissions import IsAuthenticated

from google.oauth2 import id_token
from google.auth.transport import requests
from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import EmailTokenObtainPairSerializer

from .models import Document, User
from .serializers import DocumentSerializer
import random


User = get_user_model()

class EmailTokenObtainPairView(TokenObtainPairView):
    serializer_class = EmailTokenObtainPairSerializer

def get_user(email):
    try:
        return User.objects.get(email=email)
    except User.DoesNotExist:
        return None


class SendOTPView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email","").strip()
        username = request.data.get("username","").strip()

        print("USERNAME:", repr(username))
        print("EMAIL:", repr(email))

        if not email or not username:
            return Response({"error": "Email and username required"}, status=status.HTTP_400_BAD_REQUEST)
        
        if (
            len(username.strip('"').strip("'")) < 3
            or not re.match(r'^[a-zA-Z0-9_]{3,20}$', username)
        ):
            return Response(
                {"error": "Username must be 3-20 characters and contain only letters, numbers, and underscores"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return Response({"error": "Invalid username"},
            status=status.HTTP_400_BAD_REQUEST
           )

        verified_user = User.objects.filter(email=email, is_verified=True).first()

        if verified_user:
            if verified_user.has_usable_password() and verified_user.password:
               return Response({"error": "Email already registered"}, status=status.HTTP_400_BAD_REQUEST)
            else:
                if verified_user.username == username:
                    return Response({"redirect": "complete_signup", "message": "OTP already verified. Please complete your signup."}, status=status.HTTP_200_OK)
                else:
                    return Response({"error":"Email already registered"}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(username=username, is_verified=True).exists():
            return Response({"error": "Username already exists"}, status=status.HTTP_406_NOT_ACCEPTABLE)

        User.objects.filter(username=username, is_active=False, is_verified=False).delete()
        User.objects.filter(email=email, is_active=False, is_verified=False).delete()

        otp = str(random.randint(100000, 999999))

        try:
            send_otp_email(email, otp)
        except Exception as e:
            print(f"Email error: {e}")
            return Response({"error": "Failed to send OTP email"}, status=500)

        try:
            with transaction.atomic():
                user = User.objects.create(email=email, username=username, is_active=False)
                EmailOTP.objects.create(user=user, email=email, otp=otp)
        except Exception as e:
            print(f"DB error: {e}")
            return Response({"error": "Failed to create user"}, status=500)

        return Response({"message": "OTP sent"}, status=status.HTTP_200_OK)

    
class VerifyOTPView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        otp = request.data.get("otp")

        user = User.objects.filter(email=email).first()

        if not user:
            return Response(
                {"error": "User not Found"},
                status=status.HTTP_400_BAD_REQUEST
            )

        otp_obj = EmailOTP.objects.filter(user=user, is_used=False).first()

        if not otp_obj:
            return Response(
                {"error": "OTP not found"},
                status=status.HTTP_400_BAD_REQUEST
            )

       
        if str(otp_obj.otp) != str(otp):
            return Response(
                {"error": "Invalid OTP"},
                status=status.HTTP_400_BAD_REQUEST
            )

       
        otp_obj.is_used = True
        otp_obj.save()

        user.is_verified = True
        user.is_active = True
        user.save()

        return Response(
            {"message": "OTP verified successfully"},
            status=status.HTTP_200_OK
        )
        
        

class CompleteSignupView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")
        first_name = request.data.get("first_name")
        last_name = request.data.get("last_name")

        phone = request.data.get("phone")
        age = request.data.get("age")
        address = request.data.get("address")

        user = get_user(email)

        if not user:
            return Response(
                {"error": "User not found"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not user.is_verified:
            return Response(
                {"error": "OTP not verified"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not password:
            return Response(
                {"error": "Password required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(password)
        user.first_name = first_name or ""
        user.last_name = last_name or ""

        user.phone = phone or ""
        user.age = age or None
        user.address = address or ""
        user.is_active = True

        user.save()

        return Response({
            "message": "Signup complete",
            "user": user.email
        }, status=status.HTTP_200_OK)

class ForgotPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")

        user = User.objects.filter(email=email).first()

        
        if user:
            PasswordResetToken.objects.filter(user=user, is_used=False).update(is_used=True)

            token_obj = PasswordResetToken.objects.create(user=user)

            token = str(token_obj.token)

            frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:3000")
            reset_link = f"{frontend_url}/reset-password?token={token}"

            
            message = f"Click this link to reset your password: {reset_link}"
            
            print("RESET LINK GENERATED:", reset_link)
            
            send_reset_email(email, message)

        return Response(
            {"message": "If email exists, reset link sent"},
            status=200
        )

class ResetPasswordView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token")
        new_password = request.data.get("new_password")
        confirm_password = request.data.get("confirm_password")

        if new_password != confirm_password:
            return Response({"error": "Passwords do not match"}, status=400)

        try:
            token_obj = PasswordResetToken.objects.get(token=token, is_used=False)
        except PasswordResetToken.DoesNotExist:
            return Response({"error": "Invalid or expired token"}, status=400)

        user = token_obj.user
        user.set_password(new_password)
        user.save()

        token_obj.is_used = True
        token_obj.save()

        return Response({"message": "Password reset successful"}, status=200)

class DocumentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = DocumentSerializer
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return Document.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    

class GoogleLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token")
        access_token = request.data.get("access_token")  

        if access_token:
            try:
                import requests as http_requests
                userinfo = http_requests.get(
                    "https://www.googleapis.com/oauth2/v3/userinfo",
                    headers={"Authorization": f"Bearer {access_token}"}
                ).json()

                email = userinfo.get("email")
                name = userinfo.get("name")

                if not email:
                    return Response({"error": "Email not found"}, status=status.HTTP_400_BAD_REQUEST)

                user, created = User.objects.get_or_create(
                    email=email,
                    defaults={"username": email, "first_name": name or ""}
                )

                if not created:
                    if name and user.first_name != name:
                        user.first_name = name

                if hasattr(user, "is_google_user"):
                    user.is_google_user = True

                if not user.has_usable_password():
                    user.set_unusable_password()

                user.save()

                refresh = RefreshToken.for_user(user)
                return Response({
                    "message": "Login successful",
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                })

            except Exception as e:
                print(f"Google access_token error: {e}")
                return Response({"error": "Google login failed"}, status=status.HTTP_400_BAD_REQUEST)

        if token:
            try:
                idinfo = id_token.verify_oauth2_token(
                    token,
                    requests.Request(),
                    settings.GOOGLE_CLIENT_ID
                )

                if idinfo["aud"] != settings.GOOGLE_CLIENT_ID:
                    return Response({"error": "Invalid audience"}, status=status.HTTP_400_BAD_REQUEST)

                if not idinfo.get("email_verified"):
                    return Response({"error": "Email not verified"}, status=status.HTTP_400_BAD_REQUEST)

                email = idinfo.get("email")
                name = idinfo.get("name")

                if not email:
                    return Response({"error": "Email not found"}, status=status.HTTP_400_BAD_REQUEST)

                user, created = User.objects.get_or_create(
                    email=email,
                    defaults={"username": email, "first_name": name or ""}
                )

                if not created:
                    if name and user.first_name != name:
                        user.first_name = name

                if hasattr(user, "is_google_user"):
                    user.is_google_user = True

                if not user.has_usable_password():
                    user.set_unusable_password()

                user.save()

                refresh = RefreshToken.for_user(user)
                return Response({
                    "message": "Login successful",
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                })

            except ValueError:
                return Response({"error": "Invalid or expired token"}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"error": "Token is required"}, status=status.HTTP_400_BAD_REQUEST)
        
