"""Addresses of this module. Every controller asks for AdminUser, so only admins get in."""

from fastapi import APIRouter

from modules.users.controllers.create_user_controller import create_user_controller
from modules.users.controllers.get_user_activity_controller import get_user_activity_controller
from modules.users.controllers.list_users_controller import list_users_controller
from modules.users.controllers.reset_otp_controller import reset_otp_controller
from modules.users.controllers.reset_password_controller import reset_password_controller
from modules.users.controllers.update_user_controller import update_user_controller

router = APIRouter(prefix="/users", tags=["users"])

router.post("", status_code=201)(create_user_controller)
router.get("")(list_users_controller)
router.patch("/{user_id}")(update_user_controller)
router.post("/{user_id}/reset-password")(reset_password_controller)
router.post("/{user_id}/reset-otp", status_code=204)(reset_otp_controller)
router.get("/{user_id}/activity")(get_user_activity_controller)
