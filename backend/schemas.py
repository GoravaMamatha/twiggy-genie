
from pydantic import BaseModel, EmailStr, Field
from typing import List, Literal


class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
    address: str
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: List[str] = Field(default_factory=list)
    city: str
    budget: float = Field(default=500, gt=0)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    diet: str
    city: str
    budget: float
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"



class EvalTokenRequest(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: List[str] = Field(default_factory=list)
    city: str
    budget: float = Field(default=500, gt=0)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
