import socket
import json
from typing import Optional, Tuple

class MessageFramer:
    """Gère le framing des messages avec délimiteur \n"""
    
    DELIMITER = b'\n'
    
    @classmethod
    def frame(cls, message: str) -> bytes:
        """Encapsule un message avec le délimiteur"""
        return message.encode('utf-8') + cls.DELIMITER
    
    @classmethod
    def receive(cls, sock: socket.socket, timeout: float = 5.0) -> Optional[Tuple[str, float]]:
        """Reçoit un message complet avec gestion des fragments et timeout"""
        sock.settimeout(timeout)
        buffer = b''
        
        try:
            while True:
                chunk = sock.recv(4096)
                if not chunk:
                    return None
                
                buffer += chunk
                
                # Vérifie si on a un message complet
                if cls.DELIMITER in buffer:
                    message, rest = buffer.split(cls.DELIMITER, 1)
                    return message.decode('utf-8'), len(message)
                    
        except socket.timeout:
            raise TimeoutError("Timeout lors de la réception")
        except Exception as e:
            raise ConnectionError(f"Erreur de réception: {e}")