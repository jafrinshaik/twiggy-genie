
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, ConfigDict


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    city: str = Field(min_length=2, max_length=100)
    address: str | None = None
    diet: DietType
    allergens: list[str] = []
    default_budget: int = Field(default=500, ge=1)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class EvalTokenRequest(BaseModel):
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=2, max_length=100)
    budget: int = Field(default=500, ge=1)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str | None
    email: str | None
    city: str
    address: str | None
    diet: str
    allergens: list[str]
    default_budget: int


class AuthResponse(BaseModel):
    token: str
    user: UserResponse


class EvalTokenResponse(BaseModel):
    token: str


class ProfileUpdateRequest(BaseModel):
    name: str | None = None
    city: str | None = None
    address: str | None = None
    diet: DietType | None = None
    allergens: list[str] | None = None
    default_budget: int | None = Field(default=None, ge=1)
