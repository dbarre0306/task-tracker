"""Rules for the people of a workspace that `users.create` adds."""

MAX_PEOPLE_PER_WORKSPACE = 50
"""A workspace's people, the visitor and the sample colleagues included, inactive ones too."""


def is_at_people_limit(count: int) -> bool:
    """The workspace has as many people as it may."""
    return count >= MAX_PEOPLE_PER_WORKSPACE
