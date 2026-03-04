from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Any, Dict, List
import json
import uuid

@dataclass
class SensorReading:
    """Modèle de données pour une lecture capteur"""
    sensor_id: str
    site_id: str
    timestamp: str  # ISO format string
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    pm25: Optional[float] = None
    pm10: Optional[float] = None
    ozone: Optional[float] = None
    no2: Optional[float] = None
    irrigation_state: Optional[str] = None
    battery_level: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SensorReading':
        # Filtrer uniquement les champs qui existent dans le modèle
        valid_fields = {k: v for k, v in data.items() 
                       if k in ['sensor_id', 'site_id', 'timestamp', 'temperature', 
                               'humidity', 'pm25', 'pm10', 'ozone', 'no2', 
                               'irrigation_state', 'battery_level']}
        return cls(**valid_fields)

@dataclass
class RequestMessage:
    """Message de requête client → serveur"""
    request_id: str
    timestamp: str
    sensor_reading: SensorReading
    
    @classmethod
    def create(cls, reading: SensorReading) -> 'RequestMessage':
        return cls(
            request_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow().isoformat() + 'Z',
            sensor_reading=reading
        )
    
    def to_json(self) -> str:
        return json.dumps({
            'request_id': self.request_id,
            'timestamp': self.timestamp,
            'sensor_reading': self.sensor_reading.to_dict()
        })
    
    @classmethod
    def from_json(cls, json_str: str) -> Optional['RequestMessage']:
        try:
            data = json.loads(json_str)
            
            # Gérer le cas où le message a une structure différente
            if 'sensor_reading' in data:
                # Format standard
                reading_data = data['sensor_reading']
            elif all(k in data for k in ['sensor_id', 'site_id', 'timestamp']):
                # Format plat (direct sensor reading)
                reading_data = data
                data = {
                    'request_id': data.get('request_id', str(uuid.uuid4())),
                    'timestamp': datetime.utcnow().isoformat() + 'Z',
                    'sensor_reading': reading_data
                }
            else:
                return None
            
            reading = SensorReading.from_dict(reading_data)
            return cls(
                request_id=data['request_id'],
                timestamp=data['timestamp'],
                sensor_reading=reading
            )
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            print(f"Erreur désérialisation: {e}")
            return None

@dataclass
class ResponseMessage:
    """Message de réponse serveur → client"""
    request_id: str
    status: str  # 'accepted' or 'rejected'
    errors: List[str]
    processing_time_ms: float
    
    def to_json(self) -> str:
        return json.dumps({
            'request_id': self.request_id,
            'status': self.status,
            'errors': self.errors,
            'processing_time_ms': self.processing_time_ms
        })
    
    @classmethod
    def from_json(cls, json_str: str) -> Optional['ResponseMessage']:
        try:
            data = json.loads(json_str)
            return cls(
                request_id=data['request_id'],
                status=data['status'],
                errors=data.get('errors', []),
                processing_time_ms=data.get('processing_time_ms', 0)
            )
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Erreur désérialisation réponse: {e}")
            return None