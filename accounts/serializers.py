from rest_framework import serializers
from .models import Document
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
import os


class EmailTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = "email"

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['username'] = user.username
        token['first_name'] = user.first_name
        return token


class DocumentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = ["id", "file", "file_url", "uploaded_at"]
        read_only_fields = ["user", "uploaded_at"]

    def get_file_url(self, obj):
        if obj.file:
            backend_url = os.environ.get("BACKEND_URL", "https://wfknzgts-8000.inc1.devtunnels.ms")
            return f"{backend_url}{obj.file.url}"
        return None