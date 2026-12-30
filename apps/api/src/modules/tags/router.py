"""Addresses of this module."""

from fastapi import APIRouter

from modules.tags.controllers.create_tag_controller import create_tag_controller
from modules.tags.controllers.list_tags_controller import list_tags_controller

router = APIRouter(prefix="/tags", tags=["tags"])

router.post("", status_code=201)(create_tag_controller)
router.get("")(list_tags_controller)
