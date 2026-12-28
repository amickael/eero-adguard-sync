from dataclasses import dataclass, field


@dataclass
class PiHoleCredentialSet:
    """Credentials for authenticating against a Pi-hole instance.

    Pi-hole is single-user -- there is no Web-UI username -- so this set carries
    only a token and a password, the two ways a request can be authenticated:

    * **API token** (``EAG_PIHOLE_AUTH``) — a Web interface API token, sent as the
      ``Auth`` header. This is the recommended, least-privileged option and is
      what the Docker / unRAID templates expose.
    * **Web-UI password** (``EAG_PIHOLE_PASS``) — the same password used to log in
      to the Pi-hole Web UI, sent as the ``Authorization: password`` header.

    A token is preferred when both are supplied.

    In Pi-hole v6, authentication uses session cookies and CSRF tokens rather than
    header-based API tokens, so the password field is used for authentication.
    """
    
    token: str | None = None
    password: str | None = None
    # Optional extra request params (for example ``?verbose``) that should ride
    # every API call. Empty by default so plain callers need not set it.
    params: dict = field(default_factory=dict)

    @property
    def is_configured(self) -> bool:
        """True when enough is present to attempt an authenticated call."""
        return bool(self.token) or bool(self.password)
