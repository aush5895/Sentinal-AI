from datetime import datetime
from typing import List, Optional
from collections import deque
from models import IncidentRecord, AnomalyType, DecisionType, ActionType
from utils import logger
from config import settings


class LearningMemory:
    """Learning system that improves decision-making over time"""
    
    def __init__(self):
        self.incident_history: deque = deque(maxlen=settings.incident_memory_size)
        
        # Effectiveness tracking by anomaly type
        self.anomaly_effectiveness: dict = {
            AnomalyType.CPU_SPIKE: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
            AnomalyType.MEMORY_LEAK: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
            AnomalyType.LATENCY_SURGE: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
            AnomalyType.ERROR_SPIKE: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
            AnomalyType.CORRELATED: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
        }
        
        # Action effectiveness
        self.action_effectiveness: dict = {
            ActionType.THROTTLE_REQUESTS: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
            ActionType.RESTART_SERVICE: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
            ActionType.BLOCK_IP: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
            ActionType.INCREASE_RESOURCES: {"success": 0, "total": 0, "avg_effectiveness": 0.0},
        }
        
        logger.info(f"LearningMemory initialized with capacity {settings.incident_memory_size}")
    
    def record_incident(
        self,
        anomaly_type: AnomalyType,
        initial_severity: float,
        decision_made: DecisionType,
        action_taken: ActionType,
        resolved: bool,
        resolution_time_seconds: Optional[float] = None,
        effectiveness: float = 1.0,
    ) -> None:
        """Record incident for learning"""
        
        incident = IncidentRecord(
            timestamp=datetime.utcnow(),
            anomaly_type=anomaly_type,
            initial_severity=initial_severity,
            decision_made=decision_made,
            action_taken=action_taken,
            resolved=resolved,
            resolution_time_seconds=resolution_time_seconds,
            effectiveness=effectiveness,
        )
        
        self.incident_history.append(incident)
        
        # Update statistics
        self._update_anomaly_stats(anomaly_type, resolved, effectiveness)
        if action_taken != ActionType.NONE:
            self._update_action_stats(action_taken, resolved, effectiveness)
        
        logger.info(
            f"Incident recorded: type={anomaly_type}, "
            f"resolved={resolved}, effectiveness={effectiveness:.2f}"
        )
    
    def _update_anomaly_stats(
        self,
        anomaly_type: AnomalyType,
        resolved: bool,
        effectiveness: float,
    ) -> None:
        """Update statistics for anomaly type"""
        
        stats = self.anomaly_effectiveness[anomaly_type]
        stats["total"] += 1
        if resolved:
            stats["success"] += 1
        
        # Running average
        old_avg = stats["avg_effectiveness"]
        new_avg = (old_avg * (stats["total"] - 1) + effectiveness) / stats["total"]
        stats["avg_effectiveness"] = new_avg
    
    def _update_action_stats(
        self,
        action: ActionType,
        resolved: bool,
        effectiveness: float,
    ) -> None:
        """Update statistics for action type"""
        
        stats = self.action_effectiveness[action]
        stats["total"] += 1
        if resolved:
            stats["success"] += 1
        
        # Running average
        old_avg = stats["avg_effectiveness"]
        new_avg = (old_avg * (stats["total"] - 1) + effectiveness) / stats["total"]
        stats["avg_effectiveness"] = new_avg
    
    def get_recommended_action(self, anomaly_type: AnomalyType) -> Optional[ActionType]:
        """Recommend action based on historical effectiveness"""
        
        # Find most effective action for this anomaly type
        best_action = None
        best_effectiveness = 0.0
        
        for action, stats in self.action_effectiveness.items():
            if stats["total"] < 2:
                continue
            if stats["avg_effectiveness"] > best_effectiveness:
                best_effectiveness = stats["avg_effectiveness"]
                best_action = action
        
        if best_action:
            logger.info(
                f"Recommended action for {anomaly_type}: {best_action} "
                f"(effectiveness: {best_effectiveness:.2f})"
            )
        
        return best_action
    
    def get_severity_adjustment(self, anomaly_type: AnomalyType) -> float:
        """Get severity adjustment based on resolution history"""
        
        stats = self.anomaly_effectiveness.get(anomaly_type, {})
        
        if stats.get("total", 0) < 3:
            return 1.0
        
        success_rate = stats.get("success", 0) / stats.get("total", 1)
        avg_effectiveness = stats.get("avg_effectiveness", 0.5)
        
        # Increase severity if we're not resolving this anomaly well
        if success_rate < 0.5:
            adjustment = 1.3
        elif success_rate < 0.7:
            adjustment = 1.15
        elif avg_effectiveness < 0.6:
            adjustment = 1.1
        else:
            adjustment = 1.0
        
        return min(1.5, adjustment)
    
    def get_historical_stats(self) -> dict:
        """Get summary statistics"""
        
        if not self.incident_history:
            return {
                "total_incidents": 0,
                "resolved_incidents": 0,
                "resolution_rate": 0.0,
                "avg_effectiveness": 0.0,
                "anomaly_stats": {},
                "action_stats": {},
            }
        
        total = len(self.incident_history)
        resolved = sum(1 for i in self.incident_history if i.resolved)
        avg_effectiveness = sum(i.effectiveness for i in self.incident_history) / total
        
        return {
            "total_incidents": total,
            "resolved_incidents": resolved,
            "resolution_rate": resolved / total if total > 0 else 0.0,
            "avg_effectiveness": avg_effectiveness,
            "anomaly_stats": {
                str(k): v for k, v in self.anomaly_effectiveness.items()
            },
            "action_stats": {
                str(k): v for k, v in self.action_effectiveness.items()
            },
        }
    
    def get_recent_incidents(self, limit: int = 10) -> List[IncidentRecord]:
        """Get recent incidents"""
        return list(self.incident_history)[-limit:]
    
    def clear_history(self) -> None:
        """Clear incident history (for testing)"""
        self.incident_history.clear()
        logger.info("Incident history cleared")
