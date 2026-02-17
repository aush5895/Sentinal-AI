from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime


class MetricSnapshot(BaseModel):
    """Real-time system metric snapshot"""
    timestamp: datetime
    cpu_percent: float = Field(ge=0, le=100)
    memory_percent: float = Field(ge=0, le=100)
    latency_ms: float = Field(ge=0)
    error_rate: float = Field(ge=0, le=1)
    request_count: int = Field(ge=0)
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-13T12:23:00Z",
                "cpu_percent": 45.2,
                "memory_percent": 62.1,
                "latency_ms": 125.5,
                "error_rate": 0.02,
                "request_count": 1500
            }
        }


class AnomalyType(str, Enum):
    """Types of detected anomalies"""
    CPU_SPIKE = "cpu_spike"
    MEMORY_LEAK = "memory_leak"
    LATENCY_SURGE = "latency_surge"
    ERROR_SPIKE = "error_spike"
    CORRELATED = "correlated_anomaly"


class DecisionType(str, Enum):
    """Action decision types"""
    IGNORE = "ignore"
    MONITOR = "monitor"
    MITIGATE = "mitigate"
    ESCALATE = "escalate"


class ActionType(str, Enum):
    """Available mitigation actions"""
    RESTART_SERVICE = "restart_service"
    THROTTLE_REQUESTS = "throttle_requests"
    BLOCK_IP = "block_ip"
    INCREASE_RESOURCES = "increase_resources"
    NONE = "none"


class SeverityLevel(str, Enum):
    """Alert severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AnomalyDetection(BaseModel):
    """Anomaly detection result"""
    timestamp: datetime
    anomaly_type: AnomalyType
    detected: bool
    severity: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    affected_metrics: List[str]
    baseline_value: Optional[float] = None
    current_value: float
    z_score: Optional[float] = None
    explanation: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-13T12:23:15Z",
                "anomaly_type": "cpu_spike",
                "detected": True,
                "severity": 0.78,
                "confidence": 0.92,
                "affected_metrics": ["cpu_percent"],
                "baseline_value": 45.0,
                "current_value": 88.5,
                "z_score": 3.2,
                "explanation": "CPU usage increased 96% above baseline in 30 seconds"
            }
        }


class Decision(BaseModel):
    """Decision engine output"""
    timestamp: datetime
    decision_type: DecisionType
    action: ActionType
    severity_score: float = Field(ge=0, le=1)
    reasoning: str
    confidence: float = Field(ge=0, le=1)
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-13T12:23:15Z",
                "decision_type": "mitigate",
                "action": "throttle_requests",
                "severity_score": 0.78,
                "reasoning": "CPU spike detected with 0.78 severity. Immediate throttling required.",
                "confidence": 0.85
            }
        }


class ExecutionResult(BaseModel):
    """Action execution result"""
    timestamp: datetime
    action: ActionType
    success: bool
    message: str
    execution_time_ms: float
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-13T12:23:16Z",
                "action": "throttle_requests",
                "success": True,
                "message": "Request throttling enabled: max 1000 req/s",
                "execution_time_ms": 45.2
            }
        }


class Alert(BaseModel):
    """Structured alert object"""
    timestamp: datetime
    alert_id: str
    anomaly_type: AnomalyType
    severity: SeverityLevel
    severity_score: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    action_taken: ActionType
    explanation: str
    affected_metrics: List[str]
    baseline_value: Optional[float] = None
    current_value: float
    decision_reasoning: str
    execution_result: Optional[ExecutionResult] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-13T12:23:16Z",
                "alert_id": "alert_20260213_001",
                "anomaly_type": "cpu_spike",
                "severity": "high",
                "severity_score": 0.78,
                "confidence": 0.92,
                "action_taken": "throttle_requests",
                "explanation": "CPU sustained at 88.5% for 15 seconds",
                "affected_metrics": ["cpu_percent"],
                "baseline_value": 45.0,
                "current_value": 88.5,
                "decision_reasoning": "High severity anomaly requires immediate mitigation",
                "execution_result": {
                    "timestamp": "2026-02-13T12:23:16Z",
                    "action": "throttle_requests",
                    "success": True,
                    "message": "Request throttling enabled",
                    "execution_time_ms": 45.2
                }
            }
        }


class IncidentRecord(BaseModel):
    """Historical incident record for learning"""
    timestamp: datetime
    anomaly_type: AnomalyType
    initial_severity: float
    decision_made: DecisionType
    action_taken: ActionType
    resolved: bool
    resolution_time_seconds: Optional[float] = None
    effectiveness: float = Field(ge=0, le=1)
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2026-02-13T12:20:00Z",
                "anomaly_type": "cpu_spike",
                "initial_severity": 0.78,
                "decision_made": "mitigate",
                "action_taken": "throttle_requests",
                "resolved": True,
                "resolution_time_seconds": 45.2,
                "effectiveness": 0.92
            }
        }


class SystemStatus(BaseModel):
    """Current system status"""
    uptime_seconds: float
    total_alerts_generated: int
    active_incidents: int
    resolved_incidents: int
    last_metric_timestamp: datetime
    memory_usage_bytes: int
    
    class Config:
        json_schema_extra = {
            "example": {
                "uptime_seconds": 3600.5,
                "total_alerts_generated": 12,
                "active_incidents": 2,
                "resolved_incidents": 10,
                "last_metric_timestamp": "2026-02-13T12:23:15Z",
                "memory_usage_bytes": 87654321
            }
        }
