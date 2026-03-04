import socket
import threading
import logging
import time
from typing import Dict, List
from datetime import datetime
from collections import defaultdict
from .handler import ClientHandler
from ..validation.contract import ValidationContract
from ..validation.rules import *
import json 
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IoTServer:
    """Serveur TCP pour l'ingestion de données IoT"""
    
    def __init__(self, host: str = '0.0.0.0', port: int = 9999, 
                 storage_path: str = 'data/raw/'):
        self.host = host
        self.port = port
        self.storage_path = storage_path
        self.running = False
        self.server_socket = None
        self.metrics = {
            'total_requests': 0,
            'accepted': 0,
            'rejected': 0,
            'rejection_reasons': defaultdict(int),
            'processing_times': []
        }
        
        # Initialisation du contrat de validation
        self.contract = ValidationContract([
            CorrelationIdRule(),
            RequiredFieldsRule(['sensor_id', 'site_id', 'timestamp']),
            TypeConversionRule(),
            BoundsRule(),
            CategoricalNormalizationRule()
        ])
    
    def start(self):
        """Démarre le serveur"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.running = True
        
        logger.info(f"Serveur démarré sur {self.host}:{self.port}")
        
        try:
            while self.running:
                client_socket, address = self.server_socket.accept()
                logger.info(f"Nouvelle connexion de {address}")
                
                # Création d'un thread pour chaque client
                handler = ClientHandler(client_socket, address, self.contract, self)
                thread = threading.Thread(target=handler.handle)
                thread.daemon = True
                thread.start()
                
        except KeyboardInterrupt:
            logger.info("Arrêt du serveur...")
        finally:
            self.stop()
    
    def stop(self):
        """Arrête le serveur"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        self.save_metrics()
        logger.info("Serveur arrêté")
    
    def update_metrics(self, accepted: bool, errors: List[str], processing_time: float):
        """Met à jour les métriques"""
        self.metrics['total_requests'] += 1
        self.metrics['processing_times'].append(processing_time)
        
        if accepted:
            self.metrics['accepted'] += 1
        else:
            self.metrics['rejected'] += 1
            for error in errors:
                self.metrics['rejection_reasons'][error] += 1
    
    def save_metrics(self):
        """Sauvegarde les métriques dans un fichier"""
        if self.metrics['processing_times']:
            avg_time = sum(self.metrics['processing_times']) / len(self.metrics['processing_times'])
        else:
            avg_time = 0
        
        metrics_file = f"logs/metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(metrics_file, 'w') as f:
            f.write("=== MÉTRIQUES DU SERVEUR ===\n")
            f.write(f"Total requêtes: {self.metrics['total_requests']}\n")
            f.write(f"Acceptées: {self.metrics['accepted']}\n")
            f.write(f"Rejetées: {self.metrics['rejected']}\n")
            f.write(f"Temps traitement moyen: {avg_time:.3f} ms\n\n")
            f.write("Causes de rejet:\n")
            for reason, count in self.metrics['rejection_reasons'].items():
                f.write(f"  - {reason}: {count}\n")
        
        logger.info(f"Métriques sauvegardées dans {metrics_file}")