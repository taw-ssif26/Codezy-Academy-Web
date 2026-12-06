"""Team domain: CMS-managed profiles.

Profiles are data, not markup — the frontend renders whatever the API
returns. Placeholder entries are flagged so the UI can label them honestly
until the organization supplies real profiles.
"""

import re
from typing import Annotated
from urllib.parse import urlsplit
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import Boolean, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class TeamMember(Base):
    __tablename__ = "team_members"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(160), nullable=False)
    intro: Mapped[str] = mapped_column(Text, nullable=False)
    focus: Mapped[str] = mapped_column(Text, nullable=False)
    skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    principle: Mapped[str | None] = mapped_column(Text, nullable=True)
    portrait: Mapped[str | None] = mapped_column(String(500), nullable=True)
    links: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    order: Mapped[int] = mapped_column(Integer, default=0, index=True, nullable=False)
    published: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    placeholder: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class TeamMemberOut(BaseModel):
    id: str
    name: str
    role: str
    intro: str
    focus: str
    skills: list[str] = Field(default_factory=list)
    principle: str | None = None
    portrait: str | None = None
    links: list[dict] = Field(default_factory=list)
    order: int
    published: bool
    placeholder: bool

    model_config = {"from_attributes": True}


def approved_url(value: str | None) -> str | None:
    if value is None or value == '': return None
    value=value.strip()
    try:
        parts=urlsplit(value)
        if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password or any(c.isspace() or ord(c)<32 for c in value):
            raise ValueError('Use an HTTPS URL without credentials or whitespace.')
        _=parts.port
    except ValueError:
        raise ValueError('Use a valid HTTPS URL without credentials or whitespace.')
    return value

def approved_portrait(value: str | None) -> str | None:
    if value and re.fullmatch(r'/api/v1/media/[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}',value): return value
    return approved_url(value)

class ApprovedLink(BaseModel):
    model_config=ConfigDict(extra='forbid')
    label: str = Field(min_length=1,max_length=80)
    href: str = Field(min_length=1,max_length=500)

    @field_validator('label')
    @classmethod
    def label_valid(cls,v):
        if not v.strip(): raise ValueError('Label cannot be blank.')
        return v.strip()

    @field_validator('href')
    @classmethod
    def href_valid(cls,v):
        return approved_url(v)

Skill = Annotated[str, Field(min_length=1,max_length=80)]

class TeamMemberCreate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name: str = Field(min_length=2, max_length=160)
    role: str = Field(min_length=2, max_length=160)
    intro: str = Field(min_length=10, max_length=2000)
    focus: str = Field(min_length=5, max_length=1000)
    skills: list[Skill] = Field(default_factory=list, max_length=20)
    principle: str | None = Field(default=None, max_length=500)
    portrait: str | None = Field(default=None, max_length=500)
    links: list[ApprovedLink] = Field(default_factory=list, max_length=10)
    order: int = Field(default=0,ge=0,le=100000)
    published: bool = False
    placeholder: bool = False

    @field_validator('name','role','intro','focus')
    @classmethod
    def nonblank(cls,v):
        v=v.strip()
        if not v: raise ValueError('Cannot be blank.')
        return v

    @field_validator('skills')
    @classmethod
    def valid_skills(cls,v):
        if any(not x.strip() for x in v): raise ValueError('Skills cannot be blank.')
        return [x.strip() for x in v]

    @field_validator('portrait')
    @classmethod
    def valid_portrait(cls,v): return approved_portrait(v)

class TeamMemberUpdate(BaseModel):
    model_config=ConfigDict(extra='forbid')
    name: str | None = Field(default=None, min_length=2, max_length=160)
    role: str | None = Field(default=None, min_length=2, max_length=160)
    intro: str | None = Field(default=None, min_length=10, max_length=2000)
    focus: str | None = Field(default=None, min_length=5, max_length=1000)
    skills: list[Skill] | None = Field(default=None, max_length=20)
    principle: str | None = Field(default=None, max_length=500)
    portrait: str | None = Field(default=None, max_length=500)
    links: list[ApprovedLink] | None = Field(default=None, max_length=10)
    order: int | None = Field(default=None,ge=0,le=100000)
    published: bool | None = None
    placeholder: bool | None = None

    @model_validator(mode='after')
    def validate_values(self):
        supplied=self.model_dump(exclude_unset=True)
        for key in ('name','role','intro','focus','skills','links','order','published','placeholder'):
            if key in supplied and supplied[key] is None: raise ValueError(f'{key} cannot be null.')
        for key in ('name','role','intro','focus'):
            v=getattr(self,key)
            if v is not None:
                if not v.strip(): raise ValueError(f'{key} cannot be blank.')
                setattr(self,key,v.strip())
        if self.skills is not None:
            if any(not x.strip() for x in self.skills): raise ValueError('Skills cannot be blank.')
            self.skills=[x.strip() for x in self.skills]
        if self.portrait is not None: self.portrait=approved_portrait(self.portrait)
        return self
