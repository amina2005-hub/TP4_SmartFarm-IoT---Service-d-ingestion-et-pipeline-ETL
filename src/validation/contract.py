from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from ..models.message import RequestMessage

logger = logging.getLogger(__name__)

class ValidationContract:
    """Contrat de validation des messages"""
    
    def __init__(self, rules: List['ValidationRule']):
        self.rules = rules
    
    def validate(self, request: RequestMessage) -> List[str]:
        """Valide une requête et retourne la liste des erreurs"""
        errors = []
        for rule in self.rules:
            rule_errors = rule.validate(request)
            errors.extend(rule_errors)
        return errors

class ValidationRule:
    """Classe de base pour les règles de validation"""
    
    def validate(self, request: RequestMessage) -> List[str]:
        raise NotImplementedError