from pydantic import ValidationError
from typing import Dict, Any, Optional
import json

def validate_config(config_dict: Dict[str, Any]) -> Dict[str, Any]:
    """Validate configuration dictionary and return errors if any"""
    errors = {}
    
    try:
        from config import AzureConfig, YouTubeConfig, VideoConfig, StoryConfig
        
        # Validate each config section        python main.py
        config_classes = {
            'azure': AzureConfig,
            'youtube': YouTubeConfig,
            'video': VideoConfig,
            'story': StoryConfig
        }
        
        for section, config_class in config_classes.items():
            if section in config_dict:
                try:
                    config_class.model_validate(config_dict[section])
                except ValidationError as e:
                    errors[section] = e.errors()
        
        return {'valid': len(errors) == 0, 'errors': errors}
        
    except Exception as e:
        return {'valid': False, 'errors': {'general': str(e)}}

def safe_config_update(config_dict: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    """Safely update configuration with validation"""
    try:
        # Create a copy and apply updates
        updated_config = config_dict.copy()
        updated_config.update(updates)
        
        # Validate the updated configuration
        validation_result = validate_config(updated_config)
        
        if validation_result['valid']:
            return {'success': True, 'config': updated_config}
        else:
            return {'success': False, 'errors': validation_result['errors']}
            
    except Exception as e:
        return {'success': False, 'errors': {'general': str(e)}}