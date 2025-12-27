"""
Encryption utilities for technician management
"""
try:
    from generics_framework.utils.encrypt import sign, unsign
except ImportError:
    try:
        from generics.encrypt import sign, unsign
    except ImportError:
        # Fallback - simple base64 encoding (not secure, but functional)
        import base64
        def sign(value):
            return base64.b64encode(str(value).encode()).decode()
        def unsign(value):
            return base64.b64decode(value.encode()).decode()

__all__ = ['sign', 'unsign']

