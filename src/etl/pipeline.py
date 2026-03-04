import pandas as pd
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional
from .cleaner import DataCleaner, FeatureEngineer
from .quality_report import QualityReport

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ETLPipeline:
    """Pipeline ETL complet"""
    
    def __init__(self, input_path: str, output_path: str):
        self.input_path = Path(input_path)
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)
        
        self.cleaner = DataCleaner()
        self.feature_engineer = FeatureEngineer()
        self.report_generator = QualityReport()
        
        # Setup logging du pipeline
        self.pipeline_log = []
    
    def run(self, filename: str) -> Optional[pd.DataFrame]:
        """Exécute le pipeline ETL complet"""
        
        self._log(f"Démarrage du pipeline ETL pour {filename}")
        
        try:
            # 1. CHARGEMENT
            self._log("Étape 1: Chargement des données")
            filepath = self.input_path / filename
            df_raw = self._load_data(filepath)
            self._log(f"   - {len(df_raw)} lignes chargées")
            self._log(f"   - {len(df_raw.columns)} colonnes")
            
            # Sauvegarde des données brutes
            self._save_intermediate(df_raw, "01_raw.csv")
            
            # 2. NETTOYAGE
            self._log("\nÉtape 2: Nettoyage des données")
            df_cleaned = self.cleaner.clean(df_raw)
            self._log(f"   - {len(df_cleaned)} lignes après nettoyage")
            
            # Sauvegarde des données nettoyées
            cleaned_path = self.output_path / "02_cleaned.csv"
            df_cleaned.to_csv(cleaned_path, index=False, encoding='utf-8')
            self._log(f"   - Données nettoyées sauvegardées: {cleaned_path}")
            
            # 3. CRÉATION DE FEATURES
            self._log("\nÉtape 3: Création de features dérivées")
            df_features = self.feature_engineer.create_features(df_cleaned)
            new_features = set(df_features.columns) - set(df_cleaned.columns)
            self._log(f"   - Nouvelles features créées: {list(new_features)}")
            
            # Sauvegarde avec features
            features_path = self.output_path / "03_with_features.csv"
            df_features.to_csv(features_path, index=False, encoding='utf-8')
            self._log(f"   - Données avec features sauvegardées: {features_path}")
            
            # 4. RAPPORT DE QUALITÉ
            self._log("\nÉtape 4: Génération du rapport de qualité")
            report = self.report_generator.generate(
                df_raw, df_cleaned, 
                self.cleaner.get_log(), 
                df_features
            )
            
            # Sauvegarde du rapport
            report_path = self.output_path / "04_quality_report.txt"
            self.report_generator.save(report_path, report)
            self._log(f"   - Rapport sauvegardé: {report_path}")
            
            # Sauvegarde du log du pipeline
            self._save_pipeline_log()
            
            self._log("\nPipeline ETL terminé avec succès!")
            
            return df_features
            
        except Exception as e:
            self._log(f"ERREUR dans le pipeline: {e}")
            logger.error(f"Erreur ETL: {e}", exc_info=True)
            return None
    
    def _load_data(self, filepath: Path) -> pd.DataFrame:
        """Charge les données depuis un fichier"""
        if filepath.suffix == '.jsonl':
            return pd.read_json(filepath, lines=True, encoding='utf-8')
        elif filepath.suffix == '.csv':
            return pd.read_csv(filepath, encoding='utf-8')
        else:
            raise ValueError(f"Format de fichier non supporté: {filepath.suffix}")
    
    def _save_intermediate(self, df: pd.DataFrame, filename: str):
        """Sauvegarde une étape intermédiaire"""
        path = self.output_path / filename
        df.to_csv(path, index=False, encoding='utf-8')
    
    def _log(self, message: str):
        """Ajoute une entrée au log du pipeline"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {message}"
        self.pipeline_log.append(log_entry)
        logger.info(message)
    
    def _save_pipeline_log(self):
        """Sauvegarde le log du pipeline avec encodage UTF-8"""
        log_path = self.output_path / "pipeline_log.txt"
        # Utiliser encoding='utf-8' pour supporter tous les caractères
        with open(log_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(self.pipeline_log))