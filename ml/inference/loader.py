"""
Model loader and manager
"""

import pickle
import json
from pathlib import Path
from typing import Any, Dict, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ModelLoader:
    """
    Manages loading and caching of ML models
    """
    
    def __init__(self, models_dir: str = '../saved_models'):
        """
        Initialize model loader
        
        Args:
            models_dir: Directory containing saved models
        """
        self.models_dir = Path(models_dir)
        self.loaded_models = {}
        self.metadata_cache = {}
    
    def load_model(self, model_name: str, force_reload: bool = False) -> tuple:
        """
        Load a model by name
        
        Args:
            model_name: Name of model file (without extension)
            force_reload: Force reload even if cached
            
        Returns:
            Tuple of (model, metadata)
        """
        if model_name in self.loaded_models and not force_reload:
            logger.info(f"Using cached model: {model_name}")
            return self.loaded_models[model_name], self.metadata_cache[model_name]
        
        # Find model file
        model_path = self._find_model_file(model_name)
        
        if not model_path:
            raise FileNotFoundError(f"Model not found: {model_name}")
        
        # Load model
        logger.info(f"Loading model from {model_path}")
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        
        # Load metadata
        metadata = self._load_metadata(model_path)
        
        # Cache
        self.loaded_models[model_name] = model
        self.metadata_cache[model_name] = metadata
        
        return model, metadata
    
    def _find_model_file(self, model_name: str) -> Optional[Path]:
        """Find model file in directory"""
        # Try with .pkl extension
        pkl_path = self.models_dir / f"{model_name}.pkl"
        if pkl_path.exists():
            return pkl_path
        
        # Try with .model extension
        model_path = self.models_dir / f"{model_name}.model"
        if model_path.exists():
            return model_path
        
        # Try direct path
        direct_path = Path(model_name)
        if direct_path.exists():
            return direct_path
        
        return None
    
    def _load_metadata(self, model_path: Path) -> Dict:
        """Load model metadata"""
        metadata_path = model_path.with_suffix('.json')
        
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                return json.load(f)
        
        return {}
    
    def list_available_models(self) -> list:
        """List all available models"""
        models = []
        
        for path in self.models_dir.glob('*.pkl'):
            models.append(path.stem)
        
        for path in self.models_dir.glob('*.model'):
            models.append(path.stem)
        
        return sorted(set(models))
    
    def get_model_info(self, model_name: str) -> Dict:
        """Get information about a model"""
        model_path = self._find_model_file(model_name)
        
        if not model_path:
            return {}
        
        metadata = self._load_metadata(model_path)
        
        info = {
            'name': model_name,
            'path': str(model_path),
            'size_bytes': model_path.stat().st_size,
            'metadata': metadata
        }
        
        return info
