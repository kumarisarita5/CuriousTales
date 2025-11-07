import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional

load_dotenv()

class AzureConfig(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )
    
    openai_api_key: str = Field(default_factory=lambda: os.getenv("AZURE_OPENAI_API_KEY", ""))
    openai_endpoint: str = Field(default_factory=lambda: os.getenv("AZURE_OPENAI_ENDPOINT", ""))
    openai_deployment: str = Field(default_factory=lambda: os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini"))
    speech_key: str = Field(default_factory=lambda: os.getenv("AZURE_SPEECH_KEY", ""))
    speech_region: str = Field(default_factory=lambda: os.getenv("AZURE_SPEECH_REGION", ""))

class YouTubeConfig(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        extra='forbid'
    )
    
    client_secrets_file: str = Field(default="client_secrets.json")
    scopes: List[str] = Field(default=["https://www.googleapis.com/auth/youtube.upload"])
    api_service_name: str = Field(default="youtube")
    api_version: str = Field(default="v3")

class VideoConfig(BaseModel):
    model_config = ConfigDict(
        validate_assignment=True,
        extra='forbid'
    )
    
    width: int = Field(default=1080, gt=0, le=4320)
    height: int = Field(default=1920, gt=0, le=7680)  # 9:16 aspect ratio for YouTube Shorts
    fps: int = Field(default=30, gt=0, le=120)
    duration: int = Field(default=60, gt=0, le=180)  # Max 60 seconds for Shorts
    background_color: str = Field(default="#000000", pattern=r'^#[0-9A-Fa-f]{6}$')
    text_color: str = Field(default="#FFFFFF", pattern=r'^#[0-9A-Fa-f]{6}$')
    font_size: int = Field(default=48, gt=0, le=200)

class StoryConfig(BaseModel):
    model_config = ConfigDict(
        validate_assignment=True,
        extra='forbid'
    )
    
    max_words: int = Field(default=150, gt=0, le=500)  # Optimal for 60-second video
    emotional_themes: List[str] = Field(
        default=[
            "unexpected betrayal", "shocking revelation", "life-changing moment",
            "heartbreaking loss", "incredible comeback", "forbidden love",
            "dark family secret", "miraculous survival", "devastating truth"
        ],
        min_length=1
    )

# Global configuration
config = {
    "azure": AzureConfig(),
    "youtube": YouTubeConfig(),
    "video": VideoConfig(),
    "story": StoryConfig()
}
