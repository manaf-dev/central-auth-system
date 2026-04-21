from django.core.exceptions import ValidationError
from rest_framework import serializers

from users.models import UserAccount


def validate_password_requirements(password):
    """
    Custom password validator that checks:
    - Minimum length of 8 characters
    - Not all numeric
    - At least one uppercase letter
    - At least one lowercase letter
    """
    errors = []

    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")

    if password.isdigit():
        errors.append("Password cannot be entirely numeric.")

    if not any(char.isupper() for char in password):
        errors.append("Password must contain at least one uppercase letter.")

    if not any(char.islower() for char in password):
        errors.append("Password must contain at least one lowercase letter.")

    if errors:
        raise ValidationError(errors)


class UserSignupSerializer(serializers.Serializer):
    """
    Serializer for regular user signup.
    """

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    first_name = serializers.CharField(max_length=50)
    last_name = serializers.CharField(max_length=50)
    other_names = serializers.CharField(
        max_length=100, required=False, allow_blank=True
    )
    phone_number = serializers.CharField(
        max_length=15, required=False, allow_blank=True
    )

    def validate_email(self, value):
        value = value.lower()

        if UserAccount.objects.filter(email=value).exists():
            raise serializers.ValidationError("User with this email already exists")
        return value

    def validate_password(self, value):
        try:
            validate_password_requirements(value)
        except ValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value
