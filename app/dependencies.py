
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models.user_models import User
from app.helper import decodeAccessToken, is_token_blacklisted

# oauth2_schema = OAuth2PasswordBearer(tokenUrl="api/auth/login")
oauth2_schema = OAuth2PasswordBearer(tokenUrl="/auth/login/") # tokenUrl = route of login where token is created
# OAuth2PasswordBearer tells FastAPI to Expect token from Authorization header using Bearer scheme(Bearer <jwt>).And extracts 
# token from the header automatically and passed to following fn:

def authenticate_user(token:str = Depends(oauth2_schema)):
    try:
        payload = decodeAccessToken(token)
        jti = payload.get("jti")
        if is_token_blacklisted(jti=jti) == 1: # the token is blacklisted but have not passed expiry time
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unauthorized token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        # print(payload)
        return payload
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Unauthorized token",headers={"WWW-Authenticate":"Bearer"}) from e

# using closure as dependency
def check_roles(allowed_roles:list[str]):# closure style nested dependency
    def auth(payload:Annotated[dict,Depends(authenticate_user)]):
        role = payload.get("role")
        if role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail=f"{role} are not allowed in this route",headers={"WWW-Authenticate":"Bearer"})
    return auth

# using class as dependency
# works same as check_roles
class PermissionChecker:
    def __init__(self, allowed_roles: list[str]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, db:Annotated[Session, Depends(get_db)], token: str = Depends(oauth2_schema)) -> dict:
        try:
            payload = decodeAccessToken(token) # token authentication
            jti = payload.get("jti")
            if is_token_blacklisted(jti=jti) == 1: # the token is blacklisted but have not passed expiry time
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Unauthorized token",
                    headers={"WWW-Authenticate":"Bearer"}
                )
            # to ensure that the user exists, before permitting to any API
            current_user = db.query(User).filter(User.id == payload.get("id")).first()
            if current_user is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found",headers={"WWW-Authenticate":"Bearer"}
                )
            role = current_user.role
            if role not in self.allowed_roles: #RBAC
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f" '{role}' not allowed in this route",headers={"WWW-Authenticate":"Bearer"}
                )
        except (jwt.ExpiredSignatureError,jwt.DecodeError): # catch multiple exceptions
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized token",headers={"WWW-Authenticate":"Bearer"})
        except Exception: # catches other exceptions and propagates it
            raise 
        return payload