import re

from django.contrib.auth.models import Group, User
from django.utils import timezone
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
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Item
        fields = [
            "sku",
            "description",
            "retail_price",
            "quantity",
            "storage_type",
            "expiry_date",
            "is_expired",
        ]
        extra_kwargs = {
            "storage_type": {"required": False},
            "expiry_date": {"required": False, "allow_null": True},
        }

    def to_internal_value(self, data):
        if hasattr(data, "copy"):
            data = data.copy()
        elif isinstance(data, dict):
            data = dict(data)
        if isinstance(data, dict) and data.get("expiry_date") == "":
            data["expiry_date"] = None
        return super().to_internal_value(data)

    def validate(self, attrs):
        storage_type = attrs.get(
            "storage_type",
            self.instance.storage_type if self.instance else Item.StorageType.DRY,
        )
        expiry_date = attrs.get(
            "expiry_date",
            self.instance.expiry_date if self.instance else None,
        )

        is_cold = storage_type in (
            Item.StorageType.CHILLED,
            Item.StorageType.FROZEN,
        )
        if is_cold:
            if expiry_date is None:
                raise serializers.ValidationError(
                    {"expiry_date": "Expiry date is required for chilled or frozen items."}
                )
            if expiry_date <= timezone.localdate() and (
                self.instance is None
                or "expiry_date" in attrs
                or "storage_type" in attrs
            ):
                raise serializers.ValidationError(
                    {"expiry_date": "Expiry date must be in the future for chilled or frozen items."}
                )
        return attrs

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
