from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.encrypter import Encrypter, JwtHandler
from app.auth.schemas import TokenResponse, UserCreate, UserLogin, UserRead
from app.auth.user_authenticators import InvalidCredentialError, UserAuthenticator
from app.db.models.user import User
from app.db.setup_db import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED
)
async def register(
    payload: UserCreate, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    """Create a new user and return an access token."""
    existing = await UserAuthenticator.get_user_by_email(db, payload.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered"
        )

    new_user = User(
        email=payload.email,
        password_hash=Encrypter.hash_password(payload.password),
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    token = JwtHandler.create_access_token(new_user.id)
    return TokenResponse(access_token=token, user=UserRead.model_validate(new_user))


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLogin, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    """Authenticate a user and return an access token."""
    try:
        user = await UserAuthenticator.authenticate_user_login(db, payload)
    except InvalidCredentialError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    token = JwtHandler.create_access_token(user.id)
    return TokenResponse(access_token=token, user=UserRead.model_validate(user))


@router.get("/me", response_model=UserRead)
async def me(
    current_user: User = Depends(UserAuthenticator.get_current_user),
) -> UserRead:
    """Return the current authenticated user's profile."""
    return UserRead.model_validate(current_user)
