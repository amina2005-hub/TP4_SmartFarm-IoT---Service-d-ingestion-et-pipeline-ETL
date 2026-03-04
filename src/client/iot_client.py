import socket
import time
import logging
from typing import List, Optional
from datetime import datetime
from ..models.message import RequestMessage, ResponseMessage, SensorReading
from ..protocol.framing import MessageFramer
from ..protocol.serializer import MessageSerializer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IoTClient:
    """Client IoT pour l'envoi de mesures capteurs"""
    
    def __init__(self, host: str = 'localhost', port: int = 9999, 
                 max_retries: int = 3, timeout: float = 5.0):
        self.host = host
        self.port = port
        self.max_retries = max_retries
        self.timeout = timeout
        self.processed_requests = set()  # Pour l'idempotence
    
    def send_reading(self, reading: SensorReading) -> Optional[ResponseMessage]:
        """Envoie une lecture capteur avec retries et idempotence"""
        
        request = RequestMessage.create(reading)
        
        # Vérification idempotence
        if request.request_id in self.processed_requests:
            logger.info(f"Requête {request.request_id} déjà traitée, ignorée")
            return None
        
        for attempt in range(self.max_retries):
            try:
                response = self._send_request(request)
                if response:
                    self.processed_requests.add(request.request_id)
                    logger.info(f"Requête {request.request_id} envoyée avec succès, "
                              f"statut: {response.status}")
                    return response
                    
            except Exception as e:
                logger.warning(f"Tentative {attempt + 1}/{self.max_retries} échouée: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(1 * (attempt + 1))  # Backoff exponentiel
                else:
                    logger.error(f"Échec après {self.max_retries} tentatives")
        
        return None
    
    def _send_request(self, request: RequestMessage) -> Optional[ResponseMessage]:
        """Envoie une requête et reçoit la réponse"""
        
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(self.timeout)
            sock.connect((self.host, self.port))
            
            # Envoi de la requête
            serialized = MessageSerializer.serialize_request(request)
            framed = MessageFramer.frame(serialized)
            sock.sendall(framed)
            
            # Réception de la réponse
            result = MessageFramer.receive(sock, self.timeout)
            if result:
                response_str, _ = result
                return MessageSerializer.deserialize_response(response_str)
            
            return None
    
    def send_batch(self, readings: List[SensorReading]) -> List[ResponseMessage]:
        """Envoie un lot de lectures"""
        responses = []
        for reading in readings:
            response = self.send_reading(reading)
            if response:
                responses.append(response)
            time.sleep(0.1)  # Petite pause entre les envois
        return responses