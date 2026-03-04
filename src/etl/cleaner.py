import pandas as pd
import numpy as np
from typing import Dict, Tuple, List
import logging

logger = logging.getLogger(__name__)

class DataCleaner:
    """Nettoyage et transformation des données"""
    
    def __init__(self):
        self.cleaning_log = []
    
    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Nettoie le DataFrame"""
        
        # Faire une copie explicite pour éviter les SettingWithCopyWarning
        df = df.copy()
        
        # 0. Conversion du timestamp avec gestion des fuseaux horaires
        if 'timestamp' in df.columns:
            # Sauvegarder les valeurs originales pour le log
            original_timestamps = df['timestamp'].copy()
            
            # Fonction pour normaliser les timestamps
            def normalize_timestamp(ts):
                if pd.isna(ts):
                    return ts
                try:
                    # Convertir en datetime avec pandas
                    dt = pd.to_datetime(ts)
                    # Si le timestamp a un fuseau horaire, le convertir en UTC sans fuseau
                    if hasattr(dt, 'tz') and dt.tz is not None:
                        dt = dt.tz_localize(None)  # Enlever le fuseau horaire
                    return dt
                except:
                    return pd.NaT
            
            # Appliquer la normalisation
            df['timestamp'] = df['timestamp'].apply(normalize_timestamp)
            
            # Compter les conversions échouées
            invalid_timestamps = df['timestamp'].isna().sum()
            if invalid_timestamps > 0:
                self._log(f"Timestamps invalides: {invalid_timestamps} lignes seront supprimées")
                # Supprimer les lignes avec timestamp invalide
                df = df.dropna(subset=['timestamp'])
                self._log(f"Lignes après suppression timestamps invalides: {len(df)}")
        
        # 1. Suppression des doublons métier (sensor_id + timestamp)
        if len(df) > 0:
            initial_count = len(df)
            df = df.drop_duplicates(subset=['sensor_id', 'timestamp'], keep='first')
            duplicates_removed = initial_count - len(df)
            self._log(f"Doublons supprimés: {duplicates_removed}")
        
        # 2. Normalisation des types avec .loc pour éviter les warnings
        numeric_cols = ['temperature', 'humidity', 'pm25', 'pm10', 'ozone', 'no2', 'battery_level']
        for col in numeric_cols:
            if col in df.columns:
                df.loc[:, col] = pd.to_numeric(df[col], errors='coerce')
                # Compter les conversions échouées
                invalid = df[col].isna().sum()
                if invalid > 0:
                    self._log(f"{col}: {invalid} valeurs non numériques converties en NaN")
        
        # 3. Traitement des valeurs manquantes
        df = self._handle_missing_values(df)
        
        # 4. Détection et traitement des outliers
        df = self._handle_outliers(df)
        
        # 5. Normalisation des catégories
        if 'irrigation_state' in df.columns:
            df.loc[:, 'irrigation_state'] = df['irrigation_state'].astype(str).str.upper().str.strip()
            irrigation_map = {
                'ON': 1, 'OFF': 0, 
                '1': 1, '0': 0, 
                'OUI': 1, 'NON': 0,
                'YES': 1, 'NO': 0,
                'TRUE': 1, 'FALSE': 0
            }
            # Appliquer la map, les valeurs non mappées deviennent NaN
            df.loc[:, 'irrigation_state'] = df['irrigation_state'].map(irrigation_map)
            invalid_irrigation = df['irrigation_state'].isna().sum()
            if invalid_irrigation > 0:
                self._log(f"État irrigation invalide: {invalid_irrigation} valeurs -> supprimées")
                df = df.dropna(subset=['irrigation_state'])
        
        return df
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Gère les valeurs manquantes avec justification"""
        
        df = df.copy()
        
        # Comptage des valeurs manquantes
        missing_counts = df.isnull().sum()
        missing_to_report = missing_counts[missing_counts > 0]
        if not missing_to_report.empty:
            self._log(f"Valeurs manquantes initiales:\n{missing_to_report}")
        
        # Stratégie: remplissage par la moyenne pour les mesures environnementales
        env_cols = ['temperature', 'humidity', 'pm25', 'pm10']
        for col in env_cols:
            if col in df.columns and df[col].isnull().any():
                # Calculer la moyenne sans les NaN
                mean_val = df[col].mean(skipna=True)
                if pd.notna(mean_val):  # Vérifier que la moyenne est calculable
                    missing_count = df[col].isnull().sum()
                    df.loc[:, col] = df[col].fillna(mean_val)
                    self._log(f"Colonne {col}: {missing_count} valeurs remplacées par moyenne {mean_val:.2f}")
                else:
                    self._log(f"Colonne {col}: impossible de calculer la moyenne (toutes les valeurs sont NaN)")
        
        # Pour battery_level, remplissage par 100 (valeur par défaut)
        if 'battery_level' in df.columns:
            missing_count = df['battery_level'].isnull().sum()
            if missing_count > 0:
                df.loc[:, 'battery_level'] = df['battery_level'].fillna(100)
                self._log(f"Battery_level: {missing_count} valeurs manquantes remplacées par 100")
        
        return df
    
    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """Détecte et traite les outliers avec la méthode IQR"""
        
        df = df.copy()
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            if col in ['irrigation_state']:  # Ignorer les colonnes catégorielles
                continue
            
            # Vérifier qu'il y a assez de données pour calculer les quartiles
            if df[col].count() < 4:  # Besoin d'au moins 4 points pour IQR
                continue
                
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            outliers = df[(df[col] < lower_bound) | (df[col] > upper_bound)]
            
            if not outliers.empty:
                self._log(f"Outliers détectés dans {col}: {len(outliers)} valeurs")
                
                # Remplacement des outliers par la médiane
                median_val = df[col].median()
                df.loc[df[col] < lower_bound, col] = median_val
                df.loc[df[col] > upper_bound, col] = median_val
                self._log(f"Outliers dans {col} remplacés par médiane {median_val:.2f}")
        
        return df
    
    def _log(self, message: str):
        """Ajoute une entrée au log de nettoyage"""
        self.cleaning_log.append(message)
        logger.info(f"[CLEANING] {message}")
    
    def get_log(self) -> List[str]:
        """Retourne le log de nettoyage"""
        return self.cleaning_log


class FeatureEngineer:
    """Création de features dérivées"""
    
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Crée les features dérivées"""
        df = df.copy()
        
        # Vérifier que timestamp est bien au format datetime et sans fuseau
        if 'timestamp' in df.columns:
            # Fonction pour s'assurer que tous les timestamps sont sans fuseau
            def ensure_naive_tz(ts):
                if pd.isna(ts):
                    return ts
                if hasattr(ts, 'tz') and ts.tz is not None:
                    return ts.tz_localize(None)  # Enlever le fuseau horaire
                return ts
            
            df['timestamp'] = df['timestamp'].apply(ensure_naive_tz)
            
            # S'assurer que c'est bien datetime
            if not pd.api.types.is_datetime64_any_dtype(df['timestamp']):
                df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
                df = df.dropna(subset=['timestamp'])
        
        # 1. Heat index (indice de chaleur) si température et humidité disponibles
        if 'temperature' in df.columns and 'humidity' in df.columns:
            df['heat_index'] = self._calculate_heat_index(
                df['temperature'], df['humidity']
            )
        
        # 2. Qualité de l'air composite (moyenne pondérée)
        air_quality_cols = ['pm25', 'pm10', 'ozone', 'no2']
        available_cols = [col for col in air_quality_cols if col in df.columns]
        
        if available_cols:
            # Normalisation des valeurs
            df['air_quality_index'] = df[available_cols].mean(axis=1, skipna=True)
        
        # 3. Période de la journée
        if 'timestamp' in df.columns and not df['timestamp'].isna().all():
            df['hour'] = df['timestamp'].dt.hour
            # Créer la période seulement si hour est disponible
            if 'hour' in df.columns and not df['hour'].isna().all():
                df['period'] = pd.cut(
                    df['hour'],
                    bins=[-1, 6, 12, 18, 24],
                    labels=['night', 'morning', 'afternoon', 'evening'],
                    right=False
                )
        
        # 4. Variation de température (différence avec la moyenne)
        if 'temperature' in df.columns:
            df['temp_variation'] = df['temperature'] - df['temperature'].mean()
        
        return df
    
    def _calculate_heat_index(self, temp, humidity):
        """Calcule l'indice de chaleur (formule simplifiée)"""
        import numpy as np
        
        # S'assurer que temp et humidity sont numériques
        temp = pd.to_numeric(temp, errors='coerce')
        humidity = pd.to_numeric(humidity, errors='coerce')
        
        # Initialiser avec les valeurs de température
        hi = temp.copy()
        
        # Appliquer la formule seulement pour T > 27
        mask = (temp > 27) & pd.notna(temp) & pd.notna(humidity)
        
        if mask.any():
            # Formule de l'indice de chaleur
            c1 = -8.784695
            c2 = 1.61139411
            c3 = 2.338549
            c4 = -0.14611605
            c5 = -1.2308094e-2
            c6 = -1.6424828e-2
            c7 = 2.211732e-3
            c8 = 7.2546e-4
            c9 = -3.582e-6
            
            T = temp[mask]
            R = humidity[mask]
            
            hi.loc[mask] = (c1 + c2*T + c3*R + c4*T*R + c5*T**2 + 
                           c6*R**2 + c7*T**2*R + c8*T*R**2 + c9*T**2*R**2)
        
        return hi