from rest_framework import serializers

from users.models import UserAccount


class UserSignupSerializer(serializers.Serializer):
    """
    Serializer for regular user signup.
    """

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=12)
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
        return value
