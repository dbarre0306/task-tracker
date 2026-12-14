import itertools
import re
import unicodedata
from collections.abc import Iterator


def plain_letters(text: str) -> str:
    """`text` lowercased with accents dropped and anything but a-z and 0-9 removed."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_text.lower())


def login_email(full_name: str, workspace_slug: str) -> str:
    """The address a workspace member signs in with: first initial and last name at the
    workspace, e.g. "Inès Moreau" in `blueharbor` is `imoreau@blueharbor.test`.

    `.test` is reserved for examples, so no address can belong to a real company. A one-word
    name is used whole; a name with no usable letters falls back to `user`.
    """
    words = [w for w in (plain_letters(part) for part in full_name.split()) if w]
    if len(words) >= 2:
        local = words[0][0] + words[-1]
    elif words:
        local = words[0]
    else:
        local = "user"
    return f"{local[:64]}@{workspace_slug}.test"


def numbered_emails(email: str) -> Iterator[str]:
    """`email`, then the same address numbered from 2 (`jsmith2@...`, `jsmith3@...`): the
    addresses to try, in order, when two people of a workspace have the same login name."""
    local, domain = email.split("@", 1)
    yield email
    for n in itertools.count(2):
        yield f"{local}{n}@{domain}"
