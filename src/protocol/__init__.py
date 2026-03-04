"""
Protocole réseau et sérialisation
Gestion du framing TCP et sérialisation JSON des messages
"""

from .framing import MessageFramer
from .serializer import MessageSerializer

__all__ = ['MessageFramer', 'MessageSerializer']