"""Module security: headers that are sent along with every answer."""

# Security headers that are sent with every response. They tell the browser
# what it must not do on our page.
SECURITY_HEADERS = {
    # Content-Security-Policy (CSP): scripts only from our own address.
    # Even if someone manages to smuggle <script> into a hostname and Jinja2
    # misses it, the browser does not run it.
    # 'unsafe-inline' in style-src allows style="width: 72%" on the bars.
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"),
    # Do not guess the content type, believe the server.
    "X-Content-Type-Options": "nosniff",
    # Do not tell other sites where you came from when clicking a link.
    "Referrer-Policy": "same-origin",
}


def set_security_headers(response):
    """Adds the security headers to a response and returns it."""
    for name, value in SECURITY_HEADERS.items():
        # setdefault: if a response already has the header, its value stays.
        response.headers.setdefault(name, value)
    return response
