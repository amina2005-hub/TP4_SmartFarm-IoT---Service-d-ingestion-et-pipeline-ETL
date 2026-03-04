import pandas as pd
from typing import Dict, List
from datetime import datetime

class QualityReport:
    """Génère un rapport de qualité des données"""
    
    def __init__(self):
        self.report = []
    
    def generate(self, original_df: pd.DataFrame, cleaned_df: pd.DataFrame, 
                 cleaning_log: List[str], features_df: pd.DataFrame = None) -> str:
        """Génère un rapport complet"""
        
        report = []
        report.append("=" * 50)
        report.append("RAPPORT DE QUALITÉ DES DONNÉES")
        report.append(f"Généré le: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 50)
        
        # Statistiques générales
        report.append("\n1. STATISTIQUES GÉNÉRALES")
        report.append(f"   - Lignes originales: {len(original_df)}")
        report.append(f"   - Lignes après nettoyage: {len(cleaned_df)}")
        report.append(f"   - Colonnes: {len(cleaned_df.columns)}")
        
        # Qualité des données originales
        report.append("\n2. QUALITÉ DES DONNÉES ORIGINALES")
        
        # Valeurs manquantes
        missing_original = original_df.isnull().sum()
        missing_pct_original = (missing_original / len(original_df)) * 100
        
        report.append("\n   2.1 Valeurs manquantes (original):")
        for col in original_df.columns:
            if missing_original[col] > 0:
                report.append(f"      - {col}: {missing_original[col]} ({missing_pct_original[col]:.1f}%)")
        
        # Qualité après nettoyage
        report.append("\n3. TRANSFORMATIONS APPLIQUÉES")
        for log in cleaning_log:
            # Nettoyer les caractères problématiques si nécessaire
            clean_log = log.encode('ascii', 'ignore').decode('ascii') if any(ord(c) > 127 for c in log) else log
            report.append(f"   - {clean_log}")
        
        # Doublons
        duplicates_original = original_df.duplicated(subset=['sensor_id', 'timestamp']).sum()
        duplicates_cleaned = cleaned_df.duplicated(subset=['sensor_id', 'timestamp']).sum()
        
        report.append("\n4. DOUBLONS")
        report.append(f"   - Doublons détectés: {duplicates_original}")
        report.append(f"   - Doublons après nettoyage: {duplicates_cleaned}")
        
        # Statistiques des colonnes numériques
        numeric_cols = cleaned_df.select_dtypes(include=['float64', 'int64']).columns
        if len(numeric_cols) > 0:
            report.append("\n5. STATISTIQUES DES COLONNES NUMÉRIQUES")
            stats = cleaned_df[numeric_cols].describe()
            report.append(stats.to_string())
        
        # Features dérivées
        if features_df is not None:
            new_features = set(features_df.columns) - set(cleaned_df.columns)
            if new_features:
                report.append("\n6. NOUVELLES FEATURES CRÉÉES")
                for feat in new_features:
                    report.append(f"   - {feat}")
        
        # Résumé des problèmes corrigés
        report.append("\n7. RÉSUMÉ DES CORRECTIONS")
        
        # Outliers détectés et corrigés
        report.append("\n   7.1 Corrections d'outliers:")
        for log in cleaning_log:
            if "Outliers" in log:
                clean_log = log.encode('ascii', 'ignore').decode('ascii')
                report.append(f"      {clean_log}")
        
        # Normalisation des catégories
        if 'irrigation_state' in cleaned_df.columns:
            unique_values = cleaned_df['irrigation_state'].unique()
            report.append(f"\n   7.2 Valeurs normalisées - irrigation_state: {unique_values}")
        
        report.append("\n" + "=" * 50)
        report.append("FIN DU RAPPORT")
        report.append("=" * 50)
        
        return "\n".join(report)
    
    def save(self, filename: str, content: str):
        """Sauvegarde le rapport dans un fichier avec encodage UTF-8"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)