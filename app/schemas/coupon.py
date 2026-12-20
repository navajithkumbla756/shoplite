from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class CouponCreate(BaseModel):
    code: str = Field(min_length=1, max_length=64)
    percent_off: int = Field(ge=1, le=50)
    max_uses: int = Field(ge=1)
    expires_at: datetime | None = None
    is_active: bool = True


class CouponUpdate(BaseModel):
    percent_off: int | None = Field(default=None, ge=1, le=50)
    max_uses: int | None = Field(default=None, ge=1)
    expires_at: datetime | None = None
    is_active: bool | None = None


class CouponRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    percent_off: int
    max_uses: int
    times_used: int
    expires_at: datetime | None
    is_active: bool