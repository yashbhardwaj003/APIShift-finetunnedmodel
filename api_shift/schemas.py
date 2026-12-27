"""Validated data contracts shared by providers and the Streamlit UI."""

from typing import Literal

from pydantic import BaseModel, Field


class MigrationResult(BaseModel):
    migrated_code: str = Field(
        description="Complete migrated Python source code, without Markdown fences."
    )
    changes: list[str] = Field(
        description="Short, concrete list of changes made during migration."
    )
    warnings: list[str] = Field(
        description="Potential behavior changes, assumptions, or items needing review."
    )
    migration_status: Literal["completed", "partial", "needs_review"] = Field(
        description="Whether the migration is complete, partial, or needs human review."
    )
