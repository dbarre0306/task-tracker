"""Table definitions. Entities are mapped onto these imperatively in mappers.py."""

from sqlalchemy import MetaData

# Constraint-name templates keyed by type: ix = index, uq = unique, ck = check,
# fk = foreign key, pk = primary key.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)

# Tables are added story by story (users in S1, organizations/memberships in S2, ...).
