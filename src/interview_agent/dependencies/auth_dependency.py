"""
This module contains the dependency injection functions for the LoginUser API.

These functions provide properly constructed service and repository instances
using FastAPI's dependency injection system.
"""
from fastapi import Depends
from sqlalchemy.orm import Session

from ai_usecase_spec_assist.database.db import get_db
from ai_usecase_spec_assist.repositories.auth_repository import LoginUserRepository
from ai_usecase_spec_assist.services.auth_service import LoginUserService


def get_login_user_repository(db: Session = Depends(get_db)) -> LoginUserRepository:
    """
    Provides a LoginUserRepository instance with an active database session.

    Args:
        db: SQLAlchemy session provided by FastAPI dependency injection.

    Returns:
        A LoginUserRepository instance.
    """
    return LoginUserRepository(db)


def get_login_user_service(
    repo: LoginUserRepository = Depends(get_login_user_repository)
) -> LoginUserService:
    """
    Provides a LoginUserService instance with injected repository.

    Args:
        repo: Injected LoginUserRepository instance.

    Returns:
        A LoginUserService instance.
    """
    return LoginUserService(repo)
