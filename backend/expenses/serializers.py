from rest_framework import serializers

from .models import Category, Rule, Transaction


class CategorySerializer(serializers.ModelSerializer):
    color = serializers.RegexField(r"^#[0-9a-fA-F]{6}$", required=False)

    class Meta:
        model = Category
        fields = ["id", "name", "color"]


class RuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rule
        fields = ["id", "pattern", "category"]

    def validate_pattern(self, value: str) -> str:
        value = value.strip().lower()
        if len(value) < 3:
            raise serializers.ValidationError("Use at least 3 characters, shorter patterns match too much.")
        return value


class TransactionSerializer(serializers.ModelSerializer):
    # Write-only flag: when changing a category, also remember it for this merchant next time.
    remember = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Transaction
        fields = ["id", "date", "description", "amount", "category", "remember"]

    def validate_amount(self, value):
        if value == 0:
            raise serializers.ValidationError("Amount cannot be zero.")
        return value
