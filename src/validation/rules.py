from datetime import datetime
from typing import List, Optional
import re
from .contract import ValidationRule
from ..models.message import RequestMessage

class RequiredFieldsRule(ValidationRule):
    """Vérifie que les champs obligatoires sont présents"""
    
    def __init__(self, required_fields: List[str]):
        self.required_fields = required_fields
    
    def validate(self, request: RequestMessage) -> List[str]:
        errors = []
        reading_dict = request.sensor_reading.to_dict()
        
        for field in self.required_fields:
            if field not in reading_dict or reading_dict[field] in (None, ''):
                errors.append(f"Champ obligatoire manquant ou vide: {field}")
        
        return errors

class TypeConversionRule(ValidationRule):
    """Vérifie que les types sont convertibles"""
    
    def validate(self, request: RequestMessage) -> List[str]:
        errors = []
        reading = request.sensor_reading
        
        # Vérification des types numériques
        numeric_fields = ['temperature', 'humidity', 'pm25', 'pm10', 'ozone', 'no2', 'battery_level']
        for field in numeric_fields:
            value = getattr(reading, field)
            if value is not None:
                try:
                    float(value)
                except (TypeError, ValueError):
                    errors.append(f"{field} doit être un nombre")
        
        # Vérification du timestamp
        if reading.timestamp:
            try:
                datetime.fromisoformat(reading.timestamp.replace('Z', '+00:00'))
            except (ValueError, TypeError):
                errors.append("Format de timestamp invalide")
        
        return errors

class BoundsRule(ValidationRule):
    """Vérifie que les valeurs sont dans des bornes réalistes"""
    
    BOUNDS = {
        'temperature': (-50, 60),  # Celsius
        'humidity': (0, 100),       # Pourcentage
        'pm25': (0, 1000),          # µg/m³
        'pm10': (0, 2000),           # µg/m³
        'battery_level': (0, 100)    # Pourcentage
    }
    
    def validate(self, request: RequestMessage) -> List[str]:
        errors = []
        reading = request.sensor_reading
        
        for field, (min_val, max_val) in self.BOUNDS.items():
            value = getattr(reading, field)
            if value is not None:
                try:
                    float_val = float(value)
                    if float_val < min_val or float_val > max_val:
                        errors.append(f"{field} = {value} hors bornes [{min_val}, {max_val}]")
                except (TypeError, ValueError):
                    pass  # Déjà traité par TypeConversionRule
        
        return errors

class CategoricalNormalizationRule(ValidationRule):
    """Normalise et valide les valeurs catégorielles"""
    
    VALID_IRRIGATION_STATES = {'ON', 'OFF', '1', '0', 'OUI', 'NON', 'YES', 'NO'}
    NORMALIZED_STATES = {'ON': 'ON', 'OFF': 'OFF', '1': 'ON', '0': 'OFF', 
                         'OUI': 'ON', 'NON': 'OFF', 'YES': 'ON', 'NO': 'OFF'}
    
    def validate(self, request: RequestMessage) -> List[str]:
        errors = []
        reading = request.sensor_reading
        
        if reading.irrigation_state is not None:
            state_upper = str(reading.irrigation_state).upper().strip()
            if state_upper not in self.VALID_IRRIGATION_STATES:
                errors.append(f"État irrigation invalide: {reading.irrigation_state}")
            else:
                # Normalisation
                reading.irrigation_state = self.NORMALIZED_STATES.get(state_upper, state_upper)
        
        return errors

class CorrelationIdRule(ValidationRule):
    """Vérifie la présence et validité du request_id"""
    
    def validate(self, request: RequestMessage) -> List[str]:
        errors = []
        if not request.request_id or len(request.request_id) < 8:
            errors.append("request_id invalide ou trop court")
        return errors