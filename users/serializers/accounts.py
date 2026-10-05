from rest_framework import serializers

from users.models.accounts import UserAccount


class UserAccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAccount
        exclude = [  # noqa: RUF012
            "is_superuser",
            "is_staff",
            "date_joined",
            # "last_modified",
            "last_login",
            "deleted_at",
            "is_deleted",
            "password",
        ]
        read_only_fields = [  # noqa: RUF012
            "id",
            "email_verified",
            "status",
            "is_active",
            "last_created",
        ]

    def validate_email(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        attrs = super().validate(attrs)

        if self.instance and not attrs:
            raise serializers.ValidationError({"detail": "No valid fields to update"})

        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        return data
