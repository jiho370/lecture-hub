"""Trust the certificates Windows trusts (release review 2026-11-16).

Python's network libraries bring their own list of certificate authorities (certifi). A school or company
network that inspects HTTPS installs its own authority in Windows; browsers then work and this app did not
(every request to Google, Groq or eTL failed with a certificate error). ``truststore`` makes Python ask Windows,
like a browser does.

Called once at the start of the window and of every helper. If it cannot be done the app goes on with the
built-in list, exactly as before; it never weakens verification (nothing here turns checking off).
"""
from __future__ import annotations

_done = False


def use_system_certificates() -> bool:
    """True when Python now verifies HTTPS against the Windows certificate store."""
    global _done
    if _done:
        return True
    try:
        import truststore

        truststore.inject_into_ssl()
        _done = True
    except Exception:  # noqa: BLE001 - missing package or an old Windows: keep the bundled list
        from . import applog

        applog.swallowed("Windows 인증서 저장소 사용")
    return _done
