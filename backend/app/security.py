from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, status

from .models.states import ActorRole


@dataclass(frozen=True)
class Principal:
    user_id: str
    role: ActorRole


async def current_principal(
    x_user_id: str = Header(default="demo-user"),
    x_user_role: str = Header(default="owner"),
) -> Principal:
    try:
        role = ActorRole(x_user_role.lower())
    except ValueError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown demo role") from exc
    return Principal(user_id=x_user_id, role=role)


def require_roles(*roles: ActorRole):
    async def dependency(principal: Principal = Depends(current_principal)) -> Principal:
        if principal.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "This action requires an authorized staff role")
        return principal
    return dependency
