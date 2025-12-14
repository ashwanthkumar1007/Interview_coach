"""Access layer for authentication and user session operations."""

from sqlalchemy.orm import Session
from ai_usecase_spec_assist.entities.user import User, UserSession
from datetime import datetime, timedelta
from uuid import UUID


class LoginUserRepository:
    """Repository for managing users and their sessions."""

    def __init__(self, db: Session) -> None:
        """
        Initialize the repository with a database session.

        Args:
            db: SQLAlchemy session object.
        """
        self.db: Session = db

    def get_user(self, email: str) -> User | None:
        """
        Retrieve a user by email.

        Args:
            email: The email address of the user.

        Returns:
            The User instance if found, else None.
        """
        return self.db.query(User).filter(User.email == email).first()

    def create_user(self, username: str, email: str, role: str = "user") -> User:
        """
        Create a new user.

        Args:
            username: The username of the user.
            email: The email address of the user.
            role: The role of the user (default: "user").

        Returns:
            The created User instance.
        """
        user = User(username=username, email=email, role=role)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_or_create_user(self, username: str, email: str, role: str = "user") -> User:
        """
        Retrieve a user by email, or create one if not found.

        Args:
            username: The username of the user.
            email: The email address of the user.
            role: The role of the user (default: "user").

        Returns:
            The User instance.
        """
        user = self.get_user(email)
        if not user:
            user = self.create_user(username, email, role)
        return user

    def get_user_session(self, user_id: UUID) -> UserSession | None:
        """
        Retrieve a user's session by user ID.

        Args:
            user_id: The UUID of the user.

        Returns:
            The UserSession instance if found, else None.
        """
        return self.db.query(UserSession).filter(UserSession.user_id == user_id).first()
    
    def create_session(self, user: User) -> UserSession:
        """
        Create a new session for a user.

        Args:
            user: The User instance.

        Returns:
            The created UserSession instance.
        """
        now = datetime.utcnow()
        session = UserSession(
            user_id=user.id,
            session_started_at=now,
            expires_at=now + timedelta(hours=24),
            chat_history="[]"
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def create_or_reset_session(self, user: User) -> UserSession:
        """
        Create a new session or reset an existing session for a user.

        Args:
            user: The User instance.

        Returns:
            The UserSession instance.
        """
        session = self.get_user_session(user.id)
        now = datetime.utcnow()
        if session:
            if session.expires_at < now:
                session.chat_history = "[]"
                session.session_started_at = now
                session.expires_at = now + timedelta(hours=24)
        else:
            session = UserSession(
                user_id=user.id,
                session_started_at=now,
                expires_at=now + timedelta(hours=24),
                chat_history="[]"
            )
            self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def validate_active_session(self, user: User) -> UserSession | None:
        """
        Validate and refresh a user's session if expired.

        Args:
            user: The User instance.

        Returns:
            The UserSession instance if found, else None.
        """
        session = self.get_user_session(user.id)
        now = datetime.utcnow()
        if session and session.expires_at < now:
            session.chat_history = "[]"
            session.session_started_at = now
            session.expires_at = now + timedelta(hours=24)
            self.db.commit()
            self.db.refresh(session)
        return session

    def reset_session(self, user: User) -> UserSession | None:
        """
        Reset a user's session, clearing chat history and updating timestamps.

        Args:
            user: The User instance.

        Returns:
            The updated UserSession instance if found, else None.
        """
        session = self.get_user_session(user.id)
        now = datetime.utcnow()
        if session:
            session.chat_history = "[]"
            session.session_started_at = now
            session.expires_at = now + timedelta(hours=24)
            self.db.commit()
            self.db.refresh(session)
        return session
