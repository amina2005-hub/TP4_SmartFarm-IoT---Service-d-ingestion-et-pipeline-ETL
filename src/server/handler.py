import logging
import time
import json  # ← AJOUTER CETTE LIGNE
from datetime import datetime
from typing import Optional
from ..protocol.framing import MessageFramer
from ..protocol.serializer import MessageSerializer
from ..models.message import RequestMessage, ResponseMessage

logger = logging.getLogger(__name__)

class ClientHandler:
    """Gère une connexion client"""
    
    def __init__(self, client_socket, address, contract, server):
        self.client_socket = client_socket
        self.address = address
        self.contract = contract
        self.server = server
    
    def handle(self):
        """Traite les messages du client"""
        try:
            while True:
                start_time = time.time()
                
                # Réception du message
                result = MessageFramer.receive(self.client_socket, timeout=10)
                if not result:
                    break
                
                message_str, size = result
                
                # Désérialisation avec gestion d'erreurs améliorée
                try:
                    request = MessageSerializer.deserialize_request(message_str)
                except Exception as e:
                    logger.error(f"Erreur désérialisation: {e}")
                    response = ResponseMessage(
                        request_id="unknown",
                        status="rejected",
                        errors=[f"Erreur de format: {str(e)}"],
                        processing_time_ms=0
                    )
                    self._send_response(response)
                    self.server.update_metrics(False, ["Erreur format JSON"], 0)
                    continue
                
                if not request:
                    # Message JSON invalide
                    response = ResponseMessage(
                        request_id="unknown",
                        status="rejected",
                        errors=["Format JSON invalide"],
                        processing_time_ms=0
                    )
                    self._send_response(response)
                    self.server.update_metrics(False, ["Format JSON invalide"], 0)
                    continue
                
                # Validation
                errors = self.contract.validate(request)
                accepted = len(errors) == 0
                
                processing_time = (time.time() - start_time) * 1000
                
                # Création de la réponse
                response = ResponseMessage(
                    request_id=request.request_id,
                    status="accepted" if accepted else "rejected",
                    errors=errors,
                    processing_time_ms=processing_time
                )
                
                # Envoi de la réponse
                self._send_response(response)
                
                # Log structuré
                logger.info(
                    f"request_id={request.request_id} | "
                    f"status={response.status} | "
                    f"errors={errors if errors else 'none'} | "
                    f"time={processing_time:.2f}ms | "
                    f"client={self.address}"
                )
                
                # Mise à jour des métriques
                self.server.update_metrics(accepted, errors, processing_time)
                
                # Sauvegarde si accepté
                if accepted:
                    self._save_reading(request)
                    
        except Exception as e:
            logger.error(f"Erreur avec client {self.address}: {e}")
        finally:
            try:
                self.client_socket.close()
            except:
                pass
            logger.info(f"Connexion fermée avec {self.address}")
    
    def _send_response(self, response: ResponseMessage):
        """Envoie une réponse au client"""
        try:
            response_str = MessageSerializer.serialize_response(response)
            framed = MessageFramer.frame(response_str)
            self.client_socket.sendall(framed)
        except Exception as e:
            logger.error(f"Erreur envoi réponse: {e}")
    
    def _save_reading(self, request: RequestMessage):
        """Sauvegarde une lecture valide"""
        try:
            filename = f"{self.server.storage_path}/readings_{datetime.now().strftime('%Y%m%d')}.jsonl"
            
            # S'assurer que le répertoire existe
            import os
            os.makedirs(self.server.storage_path, exist_ok=True)
            
            with open(filename, 'a') as f:
                # Sauvegarder uniquement les données pertinentes
                record = {
                    'sensor_id': request.sensor_reading.sensor_id,
                    'site_id': request.sensor_reading.site_id,
                    'timestamp': request.sensor_reading.timestamp,
                    'temperature': request.sensor_reading.temperature,
                    'humidity': request.sensor_reading.humidity,
                    'pm25': request.sensor_reading.pm25,
                    'pm10': request.sensor_reading.pm10,
                    'ozone': request.sensor_reading.ozone,
                    'no2': request.sensor_reading.no2,
                    'irrigation_state': request.sensor_reading.irrigation_state,
                    'battery_level': request.sensor_reading.battery_level
                }
                # Enlever les None
                record = {k: v for k, v in record.items() if v is not None}
                f.write(json.dumps(record) + '\n')
                
            logger.info(f"Lecture sauvegardée: {request.sensor_reading.sensor_id} à {request.sensor_reading.timestamp}")
                
        except Exception as e:
            logger.error(f"Erreur sauvegarde lecture: {e}")