"""Access layer for use case data operations."""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ai_usecase_spec_assist.entities.usecase import UseCase, UpdateHistory
from ai_usecase_spec_assist.schemas.usecase_schemas import UseCaseUpdate


class UseCaseRepository:
    """Repository for managing use cases in the database (CRUD)."""

    def __init__(self, db: Session) -> None:
        """
        Initialize the repository with a database session.

        Args:
            db: SQLAlchemy session object.
        """
        self.session: Session = db

    def create(self, data: dict) -> UseCase:
        """
        Create a new use case.

        Args:
            data: A dictionary containing the use case data.

        Returns:
            The created UseCase instance.
        """
        new_case = UseCase(**data)
        self.session.add(new_case)
        self.session.commit()
        self.session.refresh(new_case)
        return new_case

    def get_all(self) -> list[UseCase]:
        """
        Retrieve all use cases.

        Returns:
            A list of UseCase instances.
        """
        return self.session.query(UseCase).all()

    def get_by_id(self, usecase_id: UUID) -> UseCase | None:
        """
        Retrieve a use case by its UUID.

        Args:
            usecase_id: The UUID of the use case.

        Returns:
            The UseCase instance if found, else None.
        """
        return self.session.query(UseCase).filter(UseCase.id == usecase_id).first()

    def update(self, data: UseCaseUpdate) -> UseCase:
        """
        Update an existing use case.

        Args:
            data: An instance of UseCaseUpdate containing the updated data.

        Returns:
            The updated UseCase instance.

        Raises:
            HTTPException: If the use case is not found.
        """
        usecase = self.get_by_id(data.id)
        if not usecase:
            raise HTTPException(status_code=404, detail="Use case not found")

        update_data = data.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(usecase, field, value)

        self.session.commit()
        self.session.refresh(usecase)
        return usecase

    def delete(self, usecase: UseCase) -> None:
        """
        Delete a use case.

        Args:
            usecase: The UseCase instance to be deleted.
        """
        self.session.delete(usecase)
        self.session.commit()

    def get_by_name(self, name: str) -> UseCase | None:
        """
        Retrieve a use case by its name.

        Args:
            name: The name of the use case.

        Returns:
            The UseCase instance if found, else None.
        """
        return self.session.query(UseCase).filter(UseCase.name == name).first()

    def get_update_history(self, usecase_id: UUID) -> list[UpdateHistory]:
        """
        Get only 'update' history records for a given use case ID.

        Args:
            usecase_id: UUID of the use case.

        Returns:
            A list of UpdateHistory instances with operation_type = 'update'.
        """
        return (
            self.session.query(UpdateHistory)
            .filter(UpdateHistory.use_case_id == usecase_id)
            .filter(UpdateHistory.operation_type == "update")
            .order_by(UpdateHistory.changed_on.asc())
            .all()
        )
