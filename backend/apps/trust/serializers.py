from rest_framework import serializers

from apps.accounts.models import User

from .models import Report


class ReportSerializer(serializers.ModelSerializer):
    reported_user = serializers.SlugRelatedField(slug_field="nickname", queryset=User.objects.all())

    class Meta:
        model = Report
        fields = ["id", "reported_user", "match", "category", "description", "created_at", "resolved"]
        read_only_fields = ["id", "created_at", "resolved"]

    def validate(self, attrs):
        request = self.context["request"]
        if attrs["reported_user"] == request.user:
            raise serializers.ValidationError("O'zingizni report qila olmaysiz.")
        return attrs

    def create(self, validated_data):
        validated_data["reporter"] = self.context["request"].user
        return super().create(validated_data)
