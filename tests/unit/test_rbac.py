import pytest
from app.core.rbac import has_permission, check_permission, Role
from app.core.exceptions import PermissionDeniedError


class TestRBAC:

    def test_admin_has_all_permissions(self):
        """ادمین باید به همه منابع دسترسی داشته باشد"""
        permissions = [
            "user:create", "user:read", "user:update", "user:delete",
            "warehouse:create", "warehouse:read", "warehouse:update", "warehouse:delete",
            "product:create", "product:read", "product:update", "product:delete",
            "inventory:read", "inventory:update", "inventory:adjust",
            "order:create", "order:read", "order:update", "order:assign",
            "driver:create", "driver:read", "driver:update",
            "report:generate", "report:read",
        ]
        for perm in permissions:
            assert has_permission("admin", perm), f"ادمین باید دسترسی {perm} داشته باشد"

    def test_driver_limited_permissions(self):
        """راننده باید دسترسی محدود داشته باشد"""
        # Allowed
        assert has_permission("driver", "order:read") is True
        assert has_permission("driver", "product:read") is True
        assert has_permission("driver", "inventory:read") is True

        # Not allowed
        assert has_permission("driver", "order:create") is False
        assert has_permission("driver", "user:create") is False
        assert has_permission("driver", "warehouse:create") is False
        assert has_permission("driver", "inventory:adjust") is False
        assert has_permission("driver", "report:generate") is False

    def test_warehouse_manager_permissions(self):
        """مدیر انبار باید دسترسی‌های مناسب داشته باشد"""
        # Allowed
        assert has_permission("warehouse_manager", "inventory:update") is True
        assert has_permission("warehouse_manager", "inventory:adjust") is True
        assert has_permission("warehouse_manager", "product:create") is True
        assert has_permission("warehouse_manager", "report:generate") is True

        # Not allowed
        assert has_permission("warehouse_manager", "user:create") is False
        assert has_permission("warehouse_manager", "user:delete") is False
        assert has_permission("warehouse_manager", "order:assign") is False
        assert has_permission("warehouse_manager", "warehouse:delete") is False

    def test_check_permission_raises_for_unauthorized(self):
        """check_permission باید برای دسترسی غیرمجاز خطا دهد"""
        with pytest.raises(PermissionDeniedError):
            check_permission("driver", "user:create")

    def test_check_permission_passes_for_authorized(self):
        """check_permission باید برای دسترسی مجاز بدون خطا اجرا شود"""
        check_permission("admin", "user:create")
        check_permission("warehouse_manager", "inventory:adjust")
        check_permission("driver", "order:read")

    def test_invalid_role_permission(self):
        """نقش نامعتبر باید دسترسی نداشته باشد"""
        assert has_permission("unknown_role", "order:read") is False