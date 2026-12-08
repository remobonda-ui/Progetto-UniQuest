from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("La password deve avere almeno 8 caratteri")
        if v.isalnum():
            raise ValueError("La password deve contenere almeno un carattere speciale")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    email: str

    model_config = {"from_attributes": True}