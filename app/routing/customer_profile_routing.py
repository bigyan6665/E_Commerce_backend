from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.database.models.user_models import CustomerProfile
from app.dependencies import PermissionChecker
from app.helper import delete_image, upload_image
from app.schemas.apiresponse_schema import APIResponse
from app.schemas.auth_schema import Roles
from app.schemas.customerprofile_schema import (
    CustomerProfileResponse,
    LoyaltyPointsUpdate,
    Operation,
    VerificationUpdate,
)

# router = APIRouter(prefix="/customer_profile",dependencies=[Depends(check_roles([Roles.admin,Roles.customer]))])
router = APIRouter(prefix="/customer_profile")
# all the following routes will get "/customers" prefix
# all the following routes will be guarded by check_rules(). all type of users can access these routes

# admin can update any customers' pp
# customers can update own pp only
@router.put("/update_profile_picture/{userid}",response_model=APIResponse[dict])
def update_profile_picture(userid:int,db:Annotated[Session, Depends(get_db)],current_user:Annotated[dict, Depends(PermissionChecker(allowed_roles=[Roles.admin,Roles.customer]))],image:Annotated[UploadFile, File(...)]):
    # validating file types
    ALLOWED_TYPES = [".jpeg",".jpg", ".png", ".webp"]
    ext = Path(image.filename).suffix.lower()
    if ext not in ALLOWED_TYPES:
        raise HTTPException(detail="File type not supported",status_code=status.HTTP_406_NOT_ACCEPTABLE)
   
    matched_profile = db.query(CustomerProfile).filter(CustomerProfile.user_id == userid).first()
    if matched_profile is None:
        raise HTTPException(detail="Customer profile not found",status_code=status.HTTP_404_NOT_FOUND)
    
    if current_user.get("role") != Roles.admin and matched_profile.user_id != current_user.get("id"):
       raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Permission denied") 
    
    # uploading image url and public id to db
    # cloudinary ma euta customer ko sabai images basxa
    # tara db ma chai recently uploaded image ko matra url,public id basxa
    # uploading images to cloudinary
    try:
        res = upload_image(image=image,folder=f"customers_profiles/id{userid}") 
    except Exception as e:
        raise HTTPException(detail=f"Error while uploading image to cloudinary{e!s}",status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) from e
    
    try:
        # update profile
        matched_profile.image_url = res["url"]
        matched_profile.image_public_id = res["public_id"]
        db.commit()
        db.refresh(matched_profile)
    except Exception as e:
        db.rollback()
        delete_image(public_id=res["public_id"])
        raise HTTPException(detail=f"Error while uploading image url to db:{e!s}",status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) from e
    return APIResponse(message=f"Profile image with customer_id:{userid} updated successfully",success=True,content=res)

    
# admin can access any customers' profile
# customers can access own profile only
@router.get("/{userid}",response_model=APIResponse[CustomerProfileResponse])
def get_profile(userid:int,db:Annotated[Session, Depends(get_db)],current_user:Annotated[dict, Depends(PermissionChecker(allowed_roles=[Roles.admin,Roles.customer]))]):
    profile = db.query(CustomerProfile).filter(CustomerProfile.user_id == userid).first()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Customer profile not found") 
    
    if current_user.get("role") != Roles.admin and profile.user_id != current_user.get("id"):
       raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Permission denied") 

    return APIResponse(message="Customer profile fetched succesfully",success=True,content=profile)

# admin can update any customers' loyalty point
# customers can update only own loyalty points
@router.put("/update_loyalty_points/{userid}",response_model=APIResponse[CustomerProfileResponse])
def update_loyalty_points(userid:int,data:LoyaltyPointsUpdate,db:Annotated[Session, Depends(get_db)],current_user:Annotated[dict, Depends(PermissionChecker(allowed_roles=[Roles.admin,Roles.customer]))]):
    profile = db.query(CustomerProfile).filter(CustomerProfile.user_id == userid).first()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Customer profile not found") 
    
    if current_user.get("role") != Roles.admin and profile.user_id != current_user.get("id"):
       raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Permission denied") 

    try:
        if data.operation == Operation.add:
            profile.loyalty_points = profile.loyalty_points + data.points
        elif data.operation == Operation.subtract:
            if profile.loyalty_points >= data.points:
                profile.loyalty_points = profile.loyalty_points - data.points
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This much loyalty points is not available",
                )
        db.commit()
        db.refresh(profile)
    except Exception as e :
        db.rollback()
        raise HTTPException(detail=f"Error in updating loyalty points: {e!s}",status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) from e
    return APIResponse(message="Loyalty point updated successfully",success=True,content=profile)

# admin can update any customers' verification status
# customers can update only own verification status
@router.put("/update_verification_status/{userid}",response_model=APIResponse[CustomerProfileResponse])
def update_verification_status(userid:int,data:VerificationUpdate,db:Annotated[Session, Depends(get_db)],current_user:Annotated[dict, Depends(PermissionChecker(allowed_roles=[Roles.admin,Roles.customer]))]):
    profile = db.query(CustomerProfile).filter(CustomerProfile.user_id == userid).first()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Customer profile not found") 
    
    if current_user.get("role") != Roles.admin and profile.user_id != current_user.get("id"):
       raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Permission denied") 
    
    try:
        profile.is_verified = data.new_status
        db.commit()
        db.refresh(profile)
    except Exception as exc:
        db.rollback()
        raise HTTPException(detail="Error in updating verification status",status_code=status.HTTP_500_INTERNAL_SERVER_ERROR) from exc
    return APIResponse(message="Verification status updated successfully",success=True,content=profile)