"""Browser history logic using two LIFO stacks (back_stack and forward_stack)."""

import re

_HOST_LABEL_RE = re.compile(r"^[a-zA-Z0-9-]+$")


def _is_valid_host(host: str) -> bool:
    """Validate a hostname (with optional :port) for simulated browser URLs."""
    if not host:
        return False

    hostname = host
    if ":" in host:
        parts = host.rsplit(":", 1)
        hostname, port = parts[0], parts[1]
        if not port.isdigit() or not (1 <= int(port) <= 65535):
            return False

    if not hostname:
        return False

    if hostname.lower() == "localhost":
        return True

    if "." not in hostname or hostname.startswith(".") or hostname.endswith(".") or ".." in hostname:
        return False

    labels = hostname.split(".")
    for label in labels:
        if not label or label.startswith("-") or label.endswith("-") or not _HOST_LABEL_RE.match(label):
            return False
    return True


def validate_and_normalize_url(raw_url: object) -> tuple[bool, str, str]:
    """Validate and normalize a URL string.

    Returns:
        (is_valid, normalized_url_or_empty, error_message_or_empty)
    """
    if not isinstance(raw_url, str):
        return False, "", "URL must be a text string."

    cleaned = raw_url.strip()
    if not cleaned:
        return False, "", "URL cannot be empty."

    if any(ch.isspace() for ch in cleaned):
        return False, "", "URL cannot contain spaces or whitespace."

    if "://" in cleaned:
        scheme, rest = cleaned.split("://", 1)
        scheme_lower = scheme.lower()
        if scheme_lower not in ("http", "https"):
            return False, "", "Only http:// and https:// URLs are supported."
        host_part = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
        if not _is_valid_host(host_part):
            return False, "", f"Invalid host in URL: '{cleaned}'."
        return True, f"{scheme_lower}://{rest}", ""

    # Reject non-HTTP schemes like javascript:alert(1) or data:text/html
    before_slash = cleaned.split("/", 1)[0]
    if ":" in before_slash:
        maybe_host, maybe_port = before_slash.split(":", 1)
        port_only = maybe_port.split("/", 1)[0]
        if not (port_only.isdigit() and _is_valid_host(before_slash)):
            return False, "", f"Invalid or unsupported URL format: '{cleaned}'."

    host_part = cleaned.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if not _is_valid_host(host_part):
        return False, "", f"Invalid URL: '{cleaned}'. Please enter a valid domain like google.com."

    return True, f"https://{cleaned}", ""


def is_valid_url(url: object) -> bool:
    """Return True if url is already a valid stored URL string."""
    if not isinstance(url, str) or not url.strip():
        return False
    valid, normalized, _ = validate_and_normalize_url(url)
    return valid and url == normalized


class TabHistory:
    """Manages browsing history for a single tab using Back and Forward stacks."""

    def __init__(self) -> None:
        # Python lists used as LIFO stacks via .append() (push) and .pop() (pop)
        self.back_stack: list[str] = []
        self.current_page: str | None = None
        self.forward_stack: list[str] = []
        # Archive of forward branches discarded when visiting a new URL after going Back
        self.deleted_future_branches: list[dict] = []

    def _archive_forward_if_present(self, replaced_by: str) -> None:
        """Record any forward_stack pages as deleted future before clearing them."""
        if self.forward_stack:
            self.deleted_future_branches.append({
                "from_page": self.current_page,
                "replaced_by": replaced_by,
                "discarded_pages": list(reversed(self.forward_stack)),
            })

    def visit(self, raw_url: object) -> tuple[bool, str, str | None]:
        """Visit a new URL.

        Moves current_page onto back_stack (if one exists), sets current_page
        to the new URL, and clears forward_stack.
        """
        is_valid, normalized_url, error = validate_and_normalize_url(raw_url)
        if not is_valid:
            return False, error, None

        if self.current_page == normalized_url:
            # Avoid duplicating the exact same page consecutively in back_stack
            self._archive_forward_if_present(normalized_url)
            self.forward_stack.clear()
            return True, f"Reloaded {normalized_url}.", normalized_url

        self._archive_forward_if_present(normalized_url)

        if self.current_page is not None:
            self.back_stack.append(self.current_page)

        self.current_page = normalized_url
        self.forward_stack.clear()
        return True, f"Visited {normalized_url}.", normalized_url

    def back(self) -> tuple[bool, str, str | None]:
        """Move current page to forward_stack and restore top of back_stack."""
        if not self.back_stack:
            return False, "No previous page in back history.", self.current_page

        if self.current_page is not None:
            self.forward_stack.append(self.current_page)

        self.current_page = self.back_stack.pop()
        return True, f"Moved back to {self.current_page}.", self.current_page

    def forward(self) -> tuple[bool, str, str | None]:
        """Move current page to back_stack and restore top of forward_stack."""
        if not self.forward_stack:
            return False, "No forward page in forward history.", self.current_page

        if self.current_page is not None:
            self.back_stack.append(self.current_page)

        self.current_page = self.forward_stack.pop()
        return True, f"Moved forward to {self.current_page}.", self.current_page

    def reload(self) -> tuple[bool, str, str | None]:
        """Reload the current page in place without modifying back or forward stacks."""
        if self.current_page is None:
            return False, "No page is currently loaded to reload.", None
        return True, f"Reloaded {self.current_page}.", self.current_page

    def can_go_back(self) -> bool:
        """Return True if there is at least one page in back_stack."""
        return len(self.back_stack) > 0

    def can_go_forward(self) -> bool:
        """Return True if there is at least one page in forward_stack."""
        return len(self.forward_stack) > 0

    def can_reload(self) -> bool:
        """Return True if a page is currently loaded in this tab."""
        return self.current_page is not None

    def to_dict(self) -> dict:
        """Serialize tab history to a JSON-friendly dictionary."""
        return {
            "back_stack": list(self.back_stack),
            "current_page": self.current_page,
            "forward_stack": list(self.forward_stack),
            "deleted_future": [dict(branch) for branch in self.deleted_future_branches],
            "can_go_back": self.can_go_back(),
            "can_go_forward": self.can_go_forward(),
            "can_reload": self.can_reload(),
        }
