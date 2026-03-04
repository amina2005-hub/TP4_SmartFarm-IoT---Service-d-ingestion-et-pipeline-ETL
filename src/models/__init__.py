"""
Modèles de données pour l'ingestion IoT
Définit les structures de messages et les contrats de données
"""

from .message import SensorReading, RequestMessage, ResponseMessage

__all__ = ['SensorReading', 'RequestMessage', 'ResponseMessage']