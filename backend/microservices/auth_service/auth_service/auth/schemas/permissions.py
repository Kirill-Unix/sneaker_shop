from pydantic import BaseModel


class UpdatePermissions(BaseModel):
    list_permission: list[int]


class RolePermissionsResponse(BaseModel):
    role: str
    permissions: list[str]
