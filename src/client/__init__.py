"""
Client IoT pour l'envoi de mesures capteurs
Gère les connexions TCP, les retries et l'idempotence
"""

from .iot_client import IoTClient

__all__ = ['IoTClient']
