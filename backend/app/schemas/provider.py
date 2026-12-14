from pydantic import BaseModel, ConfigDict, Field, AnyHttpUrl


class ProviderCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100, pattern="^[a-zA-Z0-9._ -]+$")
    base_url: AnyHttpUrl
    api_key: str = Field(min_length=3, max_length=4_000)
    model: str = Field(min_length=1, max_length=120)
    enabled: bool = True
    is_default: bool = False


class ProviderUpdate(BaseModel):
    base_url: AnyHttpUrl | None = None
    api_key: str | None = Field(default=None, min_length=3, max_length=4_000)
    model: str | None = Field(default=None, min_length=1, max_length=120)
    enabled: bool | None = None
    is_default: bool | None = None


class ProviderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    base_url: str
    model: str
    enabled: bool
    is_default: bool
