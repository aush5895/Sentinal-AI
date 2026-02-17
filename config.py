from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application configuration"""
    
    app_name: str = "AutoPilot AI"
    debug: bool = False
    
    # Metrics streaming
    metrics_interval: float = 1.0
    
    # Anomaly detection thresholds
    zscore_threshold: float = 2.5
    memory_leak_threshold: float = 0.02
    error_rate_threshold: float = 0.05
    latency_threshold_ms: float = 500.0
    cpu_threshold_percent: float = 85.0
    
    # Learning
    incident_memory_size: int = 1000
    
    # Alerts
    alert_severity_threshold: float = 0.5
    
    # LLM (optional - for future API integration)
    llm_api_key: Optional[str] = None
    llm_model: str = "gpt-4"
    llm_endpoint: Optional[str] = None
    
    # Logging
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
