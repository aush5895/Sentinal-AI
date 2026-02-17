from datetime import datetime, timedelta
from typing import List, Optional
from collections import deque
from models import (
    Alert,
    AnomalyDetection,
    Decision,
    ExecutionResult,
    SeverityLevel,
    ActionType,
)
from utils import logger, generate_alert_id, severity_level_from_score


class AlertingSystem:
    """Generates and manages structured alerts"""
    
    def __init__(self, max_alerts: int = 10000):
        self.alerts: deque = deque(maxlen=max_alerts)
        self.alert_count: int = 0
        self.last_alert_time: dict = {}  # Track last alert per anomaly type to avoid spam
        self.alert_cooldown_seconds: int = 30
        
        logger.info(f"AlertingSystem initialized with capacity {max_alerts}")
    
    def create_alert(
        self,
        anomaly: AnomalyDetection,
        decision: Decision,
        execution_result: Optional[ExecutionResult] = None,
        explanation: str = "",
    ) -> Optional[Alert]:
        """Create alert from anomaly, decision, and execution"""
        
        # Check alert spam prevention
        if self._should_suppress_alert(anomaly):
            logger.debug(f"Alert suppressed for {anomaly.anomaly_type} (cooldown active)")
            return None
        
        # Generate alert
        severity_level = severity_level_from_score(decision.severity_score)
        alert_id = generate_alert_id()
        
        alert = Alert(
            timestamp=datetime.utcnow(),
            alert_id=alert_id,
            anomaly_type=anomaly.anomaly_type,
            severity=SeverityLevel(severity_level),
            severity_score=decision.severity_score,
            confidence=anomaly.confidence,
            action_taken=decision.action,
            explanation=anomaly.explanation,
            affected_metrics=anomaly.affected_metrics,
            baseline_value=anomaly.baseline_value,
            current_value=anomaly.current_value,
            decision_reasoning=decision.reasoning,
            execution_result=execution_result,
        )
        
        # Store and update tracking
        self.alerts.append(alert)
        self.alert_count += 1
        self.last_alert_time[anomaly.anomaly_type] = datetime.utcnow()
        
        logger.warning(
            f"[ALERT] {alert_id} - {alert.anomaly_type}: "
            f"severity={alert.severity}, action={alert.action_taken}"
        )
        
        return alert
    
    def _should_suppress_alert(self, anomaly: AnomalyDetection) -> bool:
        """Check if alert should be suppressed to prevent spam"""
        
        last_alert = self.last_alert_time.get(anomaly.anomaly_type)
        
        if last_alert is None:
            return False
        
        time_since_last = (datetime.utcnow() - last_alert).total_seconds()
        
        return time_since_last < self.alert_cooldown_seconds
    
    def get_alerts(
        self,
        limit: int = 100,
        severity: Optional[SeverityLevel] = None,
        anomaly_type: Optional[str] = None,
    ) -> List[Alert]:
        """Retrieve alerts with optional filtering"""
        
        alerts = list(self.alerts)
        
        if severity:
            alerts = [a for a in alerts if a.severity == severity]
        
        if anomaly_type:
            alerts = [a for a in alerts if str(a.anomaly_type) == anomaly_type]
        
        return alerts[-limit:]
    
    def get_recent_alerts(self, minutes: int = 5) -> List[Alert]:
        """Get alerts from last N minutes"""
        
        cutoff_time = datetime.utcnow() - timedelta(minutes=minutes)
        return [a for a in self.alerts if a.timestamp > cutoff_time]
    
    def get_alert_summary(self) -> dict:
        """Get alert statistics summary"""
        
        alerts = list(self.alerts)
        
        if not alerts:
            return {
                "total_alerts": 0,
                "by_severity": {},
                "by_anomaly_type": {},
                "by_action": {},
            }
        
        by_severity = {}
        by_anomaly_type = {}
        by_action = {}
        
        for alert in alerts:
            # By severity
            sev = str(alert.severity)
            by_severity[sev] = by_severity.get(sev, 0) + 1
            
            # By anomaly type
            anom = str(alert.anomaly_type)
            by_anomaly_type[anom] = by_anomaly_type.get(anom, 0) + 1
            
            # By action
            action = str(alert.action_taken)
            by_action[action] = by_action.get(action, 0) + 1
        
        # Calculate critical alerts
        critical_count = sum(1 for a in alerts if a.severity == SeverityLevel.CRITICAL)
        high_count = sum(1 for a in alerts if a.severity == SeverityLevel.HIGH)
        
        # Calculate resolution stats
        successful_actions = sum(
            1 for a in alerts
            if a.execution_result and a.execution_result.success
        )
        
        return {
            "total_alerts": len(alerts),
            "critical_alerts": critical_count,
            "high_alerts": high_count,
            "by_severity": by_severity,
            "by_anomaly_type": by_anomaly_type,
            "by_action": by_action,
            "successful_actions": successful_actions,
            "total_actions": sum(1 for a in alerts if a.action_taken != ActionType.NONE),
        }
    
    def get_alert_by_id(self, alert_id: str) -> Optional[Alert]:
        """Retrieve specific alert by ID"""
        
        for alert in self.alerts:
            if alert.alert_id == alert_id:
                return alert
        
        return None
    
    def clear_old_alerts(self, hours: int = 24) -> int:
        """Clear alerts older than specified hours"""
        
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        original_count = len(self.alerts)
        
        # Deque doesn't support efficient removal, so rebuild
        kept_alerts = [a for a in self.alerts if a.timestamp > cutoff_time]
        
        self.alerts.clear()
        for alert in kept_alerts:
            self.alerts.append(alert)
        
        removed = original_count - len(self.alerts)
        logger.info(f"Cleared {removed} alerts older than {hours} hours")
        
        return removed
