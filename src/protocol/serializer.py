import json
from typing import Dict, Any, Optional
from ..models.message import RequestMessage, ResponseMessage

class MessageSerializer:
    """Sérialiseur JSON défensif"""
    
    @staticmethod
    def serialize_request(request: RequestMessage) -> str:
        """Sérialise une requête"""
        return request.to_json()
    
    @staticmethod
    def deserialize_request(json_str: str) -> Optional[RequestMessage]:
        """Désérialise une requête avec gestion d'erreurs"""
        try:
            return RequestMessage.from_json(json_str)
        except Exception as e:
            print(f"Erreur détaillée désérialisation: {e}")
            return None
    
    @staticmethod
    def serialize_response(response: ResponseMessage) -> str:
        """Sérialise une réponse"""
        return json.dumps({
            'request_id': response.request_id,
            'status': response.status,
            'errors': response.errors,
            'processing_time_ms': response.processing_time_ms
        })
    
    @staticmethod
    def deserialize_response(json_str: str) -> Optional[ResponseMessage]:
        """Désérialise une réponse"""
        try:
            data = json.loads(json_str)
            return ResponseMessage(
                request_id=data['request_id'],
                status=data['status'],
                errors=data.get('errors', []),
                processing_time_ms=data.get('processing_time_ms', 0)
            )
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Erreur désérialisation réponse: {e}")
            return None