from enum import Enum
from typing import List
from functools import wraps
from app.core.exceptions import PermissionDeniedError

class Role(str, Enum):
    ADMIN = "admin"
    WAREHOUSE_MANAGER = "warehouse_manager"
    DRIVER = "driver"

# Permission definitions
PERMISSIONS = {
    "user:create": [Role.ADMIN],
    "user:read": [Role.ADMIN, Role.WAREHOUSE_MANAGER, Role.DRIVER],
    "user:update": [Role.ADMIN],
    "user:delete": [Role.ADMIN],

    "warehouse:create": [Role.ADMIN],
    "warehouse:read": [Role.ADMIN, Role.WAREHOUSE_MANAGER, Role.DRIVER],
    "warehouse:update": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
    "warehouse:delete": [Role.ADMIN],

    "product:create": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
    "product:read": [Role.ADMIN, Role.WAREHOUSE_MANAGER, Role.DRIVER],
    "product:update": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
    "product:delete": [Role.ADMIN],

    "inventory:read": [Role.ADMIN, Role.WAREHOUSE_MANAGER, Role.DRIVER],
    "inventory:update": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
    "inventory:adjust": [Role.ADMIN, Role.WAREHOUSE_MANAGER],

    "order:create": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
    "order:read": [Role.ADMIN, Role.WAREHOUSE_MANAGER, Role.DRIVER],
    "order:update": [Role.ADMIN, Role.WAREHOUSE_MANAGER, Role.DRIVER],
    "order:assign": [Role.ADMIN],

    "driver:create": [Role.ADMIN],
    "driver:read": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
    "driver:update": [Role.ADMIN, Role.DRIVER],

    "report:generate": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
    "report:read": [Role.ADMIN, Role.WAREHOUSE_MANAGER],
}

def has_permission(role: str, permission: str) -> bool:
    allowed_roles = PERMISSIONS.get(permission, [])
    try:
        return Role(role) in allowed_roles
    except ValueError:
        return False

def check_permission(role: str, permission: str) -> None:
    if not has_permission(role, permission):
        raise PermissionDeniedError()