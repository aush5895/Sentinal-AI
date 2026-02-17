import asyncio
import psutil
from datetime import datetime
from typing import List
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import JSONResponse

from config import settings
from models import (
    MetricSnapshot,
    Alert,
    SystemStatus,
    SeverityLevel,
    AnomalyType,
)
from metrics_stream import MetricsStreamGenerator
from anomaly_detection import AnomalyDetector
from reasoning_engine import ReasoningEngine
from decision_engine import DecisionEngine
from action_executor import ActionExecutor
from learning_memory import LearningMemory
from alerting import AlertingSystem
from utils import logger, setup_logging

setup_logging(settings.log_level)

# Initialize FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="Real-time Autonomous Incident Prevention Agent",
    version="1.0.0",
)

# Global state
metrics_generator: MetricsStreamGenerator = MetricsStreamGenerator()
anomaly_detector: AnomalyDetector = AnomalyDetector()
reasoning_engine: ReasoningEngine = ReasoningEngine()
action_executor: ActionExecutor = ActionExecutor()
learning_memory: LearningMemory = LearningMemory()
decision_engine: DecisionEngine = DecisionEngine(learning_memory)
alerting_system: AlertingSystem = AlertingSystem()

# Tracking
start_time: datetime = datetime.utcnow()
metrics_processed: int = 0
incidents_active: int = 0
incidents_resolved: int = 0


# Background task: Process metrics stream
async def process_metrics_stream() -> None:
    """Background task that continuously processes metrics"""
    global metrics_processed, incidents_active, incidents_resolved
    
    logger.info("Metrics processing loop started")
    
    async for metric in metrics_generator.stream():
        try:
            metrics_processed += 1
            
            # Detect anomalies
            anomalies = anomaly_detector.detect(metric)
            
            if not anomalies:
                continue
            
            # Process each detected anomaly
            for anomaly in anomalies:
                # Generate reasoning
                explanation = reasoning_engine.explain_anomaly(anomaly)
                
                # Make decision
                decisions = decision_engine.decide([anomaly])
                
                for decision in decisions:
                    # Execute action
                    execution_result = await action_executor.execute(decision)
                    
                    # Generate alert
                    alert = alerting_system.create_alert(
                        anomaly=anomaly,
                        decision=decision,
                        execution_result=execution_result,
                        explanation=explanation,
                    )
                    
                    if alert:
                        # Record incident for learning
                        incidents_active += 1
                        
                        learning_memory.record_incident(
                            anomaly_type=anomaly.anomaly_type,
                            initial_severity=anomaly.severity,
                            decision_made=decision.decision_type,
                            action_taken=decision.action,
                            resolved=execution_result.success,
                            resolution_time_seconds=execution_result.execution_time_ms / 1000,
                            effectiveness=anomaly.confidence if execution_result.success else 0.3,
                        )
                        
                        if execution_result.success:
                            incidents_resolved += 1
        
        except Exception as e:
            logger.error(f"Error in metrics processing loop: {str(e)}", exc_info=True)
            await asyncio.sleep(1)


@app.on_event("startup")
async def startup_event() -> None:
    """Start background tasks on app startup"""
    logger.info(f"Starting {settings.app_name}...")
    asyncio.create_task(process_metrics_stream())


@app.get("/", tags=["System"])
async def root() -> dict:
    """API root endpoint"""
    return {
        "service": settings.app_name,
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "metrics": "/metrics",
            "alerts": "/alerts",
            "incidents": "/incidents",
            "status": "/status",
            "docs": "/docs",
        },
    }


@app.get("/metrics", tags=["Metrics"], response_model=dict)
async def get_recent_metrics(
    limit: int = Query(10, ge=1, le=100),
) -> dict:
    """Get recent system metrics"""
    
    cpu_history = list(anomaly_detector.cpu_history)[-limit:]
    memory_history = list(anomaly_detector.memory_history)[-limit:]
    latency_history = list(anomaly_detector.latency_history)[-limit:]
    error_history = list(anomaly_detector.error_history)[-limit:]
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "metrics_count": len(cpu_history),
        "cpu_percent": cpu_history,
        "memory_percent": memory_history,
        "latency_ms": latency_history,
        "error_rate": error_history,
        "baselines": {
            "cpu_baseline": anomaly_detector.cpu_baseline,
            "memory_baseline": anomaly_detector.memory_baseline,
            "latency_baseline": anomaly_detector.latency_baseline,
            "error_baseline": anomaly_detector.error_baseline,
        },
    }


@app.get("/alerts", tags=["Alerts"], response_model=dict)
async def get_alerts(
    limit: int = Query(50, ge=1, le=1000),
    severity: str = Query(None, regex="^(low|medium|high|critical)$|^$"),
    anomaly_type: str = Query(None),
) -> dict:
    """Get alerts with optional filtering"""
    
    severity_filter = SeverityLevel(severity) if severity else None
    
    alerts = alerting_system.get_alerts(
        limit=limit,
        severity=severity_filter,
        anomaly_type=anomaly_type,
    )
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "total_count": len(alerting_system.alerts),
        "returned": len(alerts),
        "alerts": [alert.model_dump() for alert in alerts],
    }


@app.get("/alerts/{alert_id}", tags=["Alerts"])
async def get_alert_detail(alert_id: str) -> dict:
    """Get specific alert details"""
    
    alert = alerting_system.get_alert_by_id(alert_id)
    
    if not alert:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "alert": alert.model_dump(),
    }


@app.get("/alerts/summary", tags=["Alerts"])
async def get_alerts_summary() -> dict:
    """Get alert statistics summary"""
    
    summary = alerting_system.get_alert_summary()
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "summary": summary,
    }


@app.get("/incidents", tags=["Incidents"])
async def get_incidents(
    limit: int = Query(100, ge=1, le=1000),
) -> dict:
    """Get recent incidents from learning memory"""
    
    incidents = learning_memory.get_recent_incidents(limit)
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "total_in_memory": len(learning_memory.incident_history),
        "returned": len(incidents),
        "incidents": [incident.model_dump() for incident in incidents],
    }


@app.get("/incidents/stats", tags=["Incidents"])
async def get_incidents_stats() -> dict:
    """Get incident statistics"""
    
    stats = learning_memory.get_historical_stats()
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "statistics": stats,
    }


@app.get("/status", tags=["System"], response_model=SystemStatus)
async def get_system_status() -> SystemStatus:
    """Get current system status"""
    
    uptime = (datetime.utcnow() - start_time).total_seconds()
    
    # Get memory usage
    try:
        memory_usage = psutil.Process().memory_info().rss
    except:
        memory_usage = 0
    
    return SystemStatus(
        uptime_seconds=uptime,
        total_alerts_generated=alerting_system.alert_count,
        active_incidents=incidents_active,
        resolved_incidents=incidents_resolved,
        last_metric_timestamp=datetime.utcnow(),
        memory_usage_bytes=memory_usage,
    )


@app.get("/executor/status", tags=["Executor"])
async def get_executor_status() -> dict:
    """Get action executor status"""
    
    return {
        "timestamp": datetime.utcnow().isoformat(),
        "executor_status": action_executor.get_status(),
    }


@app.get("/health", tags=["System"])
async def health_check() -> dict:
    """Health check endpoint"""
    
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "metrics_processed": metrics_processed,
    }


@app.get("/config", tags=["System"])
async def get_config() -> dict:
    """Get application configuration"""
    
    return {
        "app_name": settings.app_name,
        "debug": settings.debug,
        "anomaly_detection": {
            "zscore_threshold": settings.zscore_threshold,
            "memory_leak_threshold": settings.memory_leak_threshold,
            "error_rate_threshold": settings.error_rate_threshold,
            "latency_threshold_ms": settings.latency_threshold_ms,
            "cpu_threshold_percent": settings.cpu_threshold_percent,
        },
        "alerting": {
            "alert_severity_threshold": settings.alert_severity_threshold,
        },
        "learning": {
            "incident_memory_size": settings.incident_memory_size,
        },
    }


if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting {settings.app_name} on http://0.0.0.0:8000")
    logger.info("API Documentation: http://0.0.0.0:8000/docs")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
