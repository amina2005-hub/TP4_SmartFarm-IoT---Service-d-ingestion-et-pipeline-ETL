#!/usr/bin/env python3
"""
SmartFarm IoT - Service d'ingestion et pipeline ETL
"""

import argparse
import sys
import time
import logging
import os
from pathlib import Path
from datetime import datetime

# =============================================
# CONFIGURATION AVANCÉE DES LOGS
# =============================================

# Créer le dossier logs s'il n'existe pas
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# Générer un nom de fichier de log avec timestamp
log_filename = LOG_DIR / f"smartfarm_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"

# Configuration du logging vers fichier ET console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_filename, encoding='utf-8'),  # Écriture dans fichier
        logging.StreamHandler(sys.stdout)                      # Affichage console
    ]
)

# Logger principal
logger = logging.getLogger(__name__)

# =============================================
# FONCTIONS PRINCIPALES
# =============================================

def create_directories():
    """Crée les répertoires nécessaires"""
    dirs = ['data/raw', 'data/processed', 'logs', 'outputs']
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)
        print(f"  ✅ Répertoire créé: {d}")
        logger.info(f"Répertoire vérifié/créé: {d}")

def run_server(host='localhost', port=9999, debug=False):
    """Lance le serveur avec option debug"""
    if debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("🔧 Mode DEBUG activé")
        print("🔧 Mode DEBUG activé")
    
    logger.info(f"🚀 Démarrage du serveur sur {host}:{port}")
    print(f"🚀 Démarrage du serveur sur {host}:{port}")
    
    try:
        # Import ici pour éviter les imports circulaires
        from src.server.iot_server import IoTServer
        
        server = IoTServer(host=host, port=port)
        logger.info("✅ Serveur initialisé avec succès")
        server.start()
        
    except KeyboardInterrupt:
        logger.info("🛑 Arrêt demandé par l'utilisateur")
        print("\n🛑 Arrêt du serveur...")
        if 'server' in locals():
            server.stop()
    except Exception as e:
        logger.error(f"❌ Erreur serveur: {e}", exc_info=True)
        print(f"❌ Erreur serveur: {e}")
        if debug:
            import traceback
            traceback.print_exc()
    finally:
        logger.info("🏁 Serveur arrêté")

def run_client(host='localhost', port=9999, test_file=None, debug=False):
    """Lance le client avec option debug"""
    if debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("🔧 Mode DEBUG activé")
        print("🔧 Mode DEBUG activé")
    
    logger.info(f"📱 Client démarré - Connexion à {host}:{port}")
    
    try:
        from src.client.iot_client import IoTClient
        from src.models.message import SensorReading
        
        client = IoTClient(host=host, port=port)
        logger.info("✅ Client initialisé")
        
        if test_file:
            # Chargement des lectures depuis un fichier
            import json
            logger.info(f"📂 Chargement du fichier: {test_file}")
            print(f"📂 Chargement du fichier: {test_file}")
            
            try:
                with open(test_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                readings = []
                for i, item in enumerate(data):
                    try:
                        reading = SensorReading(**item)
                        readings.append(reading)
                        logger.debug(f"Lecture {i+1} chargée: {item.get('sensor_id')}")
                        if debug:
                            print(f"   Lecture {i+1}: {item.get('sensor_id')} - OK")
                    except Exception as e:
                        logger.warning(f"Lecture {i+1} invalide: {e}")
                        print(f"   ❌ Lecture {i+1} invalide: {e}")
                
                logger.info(f"📤 Envoi de {len(readings)} lectures...")
                print(f"📤 Envoi de {len(readings)} lectures...")
                
                start_time = time.time()
                responses = client.send_batch(readings)
                elapsed = time.time() - start_time
                
                accepted = sum(1 for r in responses if r and r.status == 'accepted')
                rejected = sum(1 for r in responses if r and r.status == 'rejected')
                failed = len(readings) - len(responses)
                
                logger.info(f"✅ Résultats: {accepted} acceptées, {rejected} rejetées, {failed} échecs, temps: {elapsed:.2f}s")
                print(f"✅ Résultats: {accepted} acceptées, {rejected} rejetées, {failed} échecs")
                
            except FileNotFoundError:
                logger.error(f"❌ Fichier non trouvé: {test_file}")
                print(f"❌ Fichier non trouvé: {test_file}")
            except json.JSONDecodeError as e:
                logger.error(f"❌ Erreur JSON: {e}")
                print(f"❌ Erreur JSON: {e}")
        
        else:
            # Mode interactif
            logger.info("💬 Mode interactif démarré")
            print("💬 Mode interactif. Entrez 'quit' pour quitter.")
            while True:
                try:
                    sensor_id = input("sensor_id: ")
                    if sensor_id == 'quit':
                        logger.info("👋 Fin du mode interactif")
                        break
                    
                    site_id = input("site_id: ")
                    timestamp = input("timestamp (YYYY-MM-DD HH:MM:SS): ")
                    temperature = input("temperature (optionnel): ")
                    humidity = input("humidity (optionnel): ")
                    irrigation = input("irrigation (ON/OFF, optionnel): ")
                    
                    reading = SensorReading(
                        sensor_id=sensor_id,
                        site_id=site_id,
                        timestamp=timestamp,
                        temperature=float(temperature) if temperature else None,
                        humidity=float(humidity) if humidity else None,
                        irrigation_state=irrigation if irrigation else None
                    )
                    
                    logger.info(f"📤 Envoi lecture - sensor: {sensor_id}, site: {site_id}")
                    print("📤 Envoi...")
                    
                    response = client.send_reading(reading)
                    
                    if response:
                        logger.info(f"📥 Réponse: {response.status} - {response.errors if response.errors else 'OK'}")
                        print(f"📥 Réponse: {response.status}")
                        if response.errors:
                            print(f"⚠️  Erreurs: {response.errors}")
                        if debug:
                            print(f"   Temps: {response.processing_time_ms:.2f}ms")
                    
                except KeyboardInterrupt:
                    logger.info("👋 Interruption clavier")
                    break
                except Exception as e:
                    logger.error(f"❌ Erreur: {e}", exc_info=debug)
                    print(f"❌ Erreur: {e}")
                    if debug:
                        import traceback
                        traceback.print_exc()
    
    except Exception as e:
        logger.error(f"❌ Erreur client: {e}", exc_info=True)
        print(f"❌ Erreur client: {e}")

def run_etl(input_file=None, debug=False):
    """Lance le pipeline ETL avec option debug"""
    if debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("🔧 Mode DEBUG activé")
        print("🔧 Mode DEBUG activé")
    
    logger.info("🚀 Démarrage du pipeline ETL")
    print("🚀 Démarrage du pipeline ETL")
    
    try:
        from src.etl.pipeline import ETLPipeline
        
        # Si aucun fichier spécifié, prendre le plus récent
        if not input_file:
            raw_files = list(Path('data/raw').glob('*.jsonl'))
            if not raw_files:
                logger.error("❌ Aucun fichier trouvé dans data/raw/")
                print("❌ Aucun fichier trouvé dans data/raw/")
                return
            input_file = str(max(raw_files, key=lambda p: p.stat().st_mtime))
            logger.info(f"📂 Fichier le plus récent: {input_file}")
            print(f"📂 Fichier le plus récent: {input_file}")
        
        pipeline = ETLPipeline(
            input_path='data/raw',
            output_path='outputs'
        )
        
        start_time = time.time()
        result = pipeline.run(Path(input_file).name)
        elapsed = time.time() - start_time
        
        if result is not None:
            logger.info(f"✅ ETL terminé avec succès en {elapsed:.2f}s")
            print(f"✅ ETL terminé avec succès en {elapsed:.2f}s")
            
            # Afficher les fichiers générés
            output_files = list(Path('outputs').glob('*'))
            logger.info(f"📁 Fichiers générés dans outputs/: {len(output_files)} fichiers")
            print(f"📁 Fichiers générés dans outputs/:")
            for f in output_files:
                size = f.stat().st_size
                logger.debug(f"   - {f.name} ({size} bytes)")
                print(f"   - {f.name} ({size} bytes)")
        else:
            logger.error("❌ Échec de l'ETL")
            print("❌ Échec de l'ETL")
    
    except Exception as e:
        logger.error(f"❌ Erreur ETL: {e}", exc_info=True)
        print(f"❌ Erreur ETL: {e}")

# =============================================
# POINT D'ENTRÉE PRINCIPAL
# =============================================

def main():
    parser = argparse.ArgumentParser(description='SmartFarm IoT Platform')
    parser.add_argument('mode', choices=['server', 'client', 'etl'],
                       help='Mode d\'exécution')
    parser.add_argument('--host', default='localhost',
                       help='Hôte du serveur')
    parser.add_argument('--port', type=int, default=9999,
                       help='Port du serveur')
    parser.add_argument('--file', help='Fichier de test pour le client')
    parser.add_argument('--debug', action='store_true',
                       help='Activer le mode debug')
    
    args = parser.parse_args()
    
    # Configuration du niveau de log selon debug
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Afficher la configuration
    print("\n" + "=" * 60)
    print(f"🚀 SMARTFARM IOT - Mode: {args.mode}")
    print(f"📅 Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📝 Fichier de log: {log_filename}")
    if args.debug:
        print(f"🔧 Mode DEBUG: Activé")
    print("=" * 60 + "\n")
    
    # Logger le démarrage
    logger.info(f"Démarrage de l'application - Mode: {args.mode}")
    logger.info(f"Arguments: {args}")
    
    # Création des répertoires
    print("📁 Vérification des répertoires...")
    create_directories()
    
    # Exécution selon le mode
    print("")
    try:
        if args.mode == 'server':
            run_server(args.host, args.port, args.debug)
        elif args.mode == 'client':
            run_client(args.host, args.port, args.file, args.debug)
        elif args.mode == 'etl':
            run_etl(args.file, args.debug)
    except Exception as e:
        logger.critical(f"❌ Erreur fatale: {e}", exc_info=True)
        print(f"❌ Erreur fatale: {e}")
        sys.exit(1)
    finally:
        logger.info("🏁 Application terminée")
        print(f"\n📝 Logs disponibles dans: {log_filename}")

if __name__ == '__main__':
    main()