import re

from django.contrib.auth.models import Group, User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Item, ShopItem, TransferItem


class ShopUserCreateSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    username = serializers.CharField(
        max_length=150,
        trim_whitespace=True,
        validators=[UnicodeUsernameValidator()],
    )
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    password = serializers.CharField(
        write_only=True,
        min_length=8,
        trim_whitespace=False,
    )
    groups = serializers.SerializerMethodField(read_only=True)

    def get_groups(self, obj):
        return list(obj.groups.values_list("name", flat=True))

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(
                "A user with that username already exists."
            )
        return value

    def validate(self, attrs):
        candidate = User(
            username=attrs.get("username", ""),
            email=attrs.get("email", ""),
        )
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                {"password": list(exc.messages)}
            ) from exc
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
        )
        shop_group, _ = Group.objects.get_or_create(name="shop_users")
        user.groups.add(shop_group)
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "groups"]


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ["sku", "description", "retail_price", "quantity"]

    def validate_quantity(self, value):
        if not re.match(r"^\d+$", str(value)):
            raise serializers.ValidationError("Quantity must be a valid integer.")
        return int(value)

    def validate_retail_price(self, value):
        if not re.match(r"^\d+(\.\d{1,2})?$", str(value)):
            raise serializers.ValidationError(
                "Retail price must be a valid price (2 decimal places max)."
            )
        return float(value)


class ShopItemSerializer(serializers.ModelSerializer):
    item = ItemSerializer(required=False, allow_null=True)
    shop_user = UserSerializer()
    item_is_active = serializers.SerializerMethodField()
    item_description = serializers.SerializerMethodField()
    item_sku = serializers.SerializerMethodField()

    class Meta:
        model = ShopItem
        fields = ["shop_user", "item", "quantity", "last_updated", "item_is_active", "item_description", "item_sku"]

    def get_item_is_active(self, obj):
        if obj.item:
            return getattr(obj.item, 'is_active', False)
        return False

    def get_item_description(self, obj):
        if obj.item:
            return getattr(obj.item, 'description', None)
        return None

    def get_item_sku(self, obj):
        if obj.item:
            return getattr(obj.item, 'sku', None)
        return None


class TransferItemSerializer(serializers.ModelSerializer):
    item = ItemSerializer()
    shop_user = UserSerializer()

    class Meta:
        model = TransferItem
        fields = ["shop_user", "item", "quantity", "ordered", "last_updated"]
