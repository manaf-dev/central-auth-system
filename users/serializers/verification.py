from rest_framework import serializers

from users.models.verification import PasswordResetToken, VerificationToken


class PasswordResetTokenSerializer(serializers.ModelSerializer):
    """Serializer for the password reset token model"""

    class Meta:
        model = PasswordResetToken
        fields = "__all__"


class VerificationTokenSerializer(serializers.ModelSerializer):
    """Serializer for the verification token model"""

    class Meta:
        model = VerificationToken
        fields = "__all__"
