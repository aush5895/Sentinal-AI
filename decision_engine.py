from datetime import datetime
from typing import List
from models import AnomalyDetection, Decision, DecisionType, ActionType, AnomalyType
from utils import logger
from config import settings


class DecisionEngine:

    def __init__(self, learning_memory):
        self.learning_memory = learning_memory
        logger.info("DecisionEngine initialized with learning support")
    
    def decide(self, anomalies: List[AnomalyDetection]) -> List[Decision]:
        """Make decisions based on detected anomalies"""
        
        decisions: List[Decision] = []
        
        for anomaly in anomalies:
            if not anomaly.detected:
                continue
            
            decision = self._make_decision(anomaly)
            decisions.append(decision)
            
            logger.info(
                f"Decision made: {decision.decision_type} "
                f"(action: {decision.action}, severity: {decision.severity_score:.2f})"
            )
        
        return decisions
    
    def _make_decision(self, anomaly: AnomalyDetection) -> Decision:
        """Make decision for individual anomaly"""
        
        # Calculate combined severity score
        severity_score = anomaly.severity * anomaly.confidence
        recommended_action = None

        # Route to appropriate decision type based on severity and confidence
        if severity_score < settings.alert_severity_threshold:
            decision_type = DecisionType.IGNORE
            action = ActionType.NONE
            reasoning = f"Anomaly severity {severity_score:.2f} below threshold {settings.alert_severity_threshold}. Monitoring."
        
        elif severity_score < 0.5:
            decision_type = DecisionType.MONITOR
            action = ActionType.NONE
            reasoning = f"Moderate anomaly ({severity_score:.2f}). Increase monitoring frequency, no action."
        
        elif anomaly.anomaly_type == AnomalyType.CPU_SPIKE:
            if severity_score > 0.8:
                decision_type = DecisionType.MITIGATE
                action = ActionType.THROTTLE_REQUESTS
                reasoning = (
                    f"High CPU spike severity ({severity_score:.2f}). "
                    "Throttling requests to reduce load."
                )
            else:
                decision_type = DecisionType.MONITOR
                action = ActionType.NONE
                reasoning = f"CPU spike detected ({severity_score:.2f}). Monitoring."
        
        elif anomaly.anomaly_type == AnomalyType.MEMORY_LEAK:
            if severity_score > 0.7:
                decision_type = DecisionType.ESCALATE
                action = ActionType.RESTART_SERVICE
                reasoning = (
                    f"Memory leak detected with high severity ({severity_score:.2f}). "
                    "Escalating for immediate restart."
                )
            else:
                decision_type = DecisionType.MONITOR
                action = ActionType.NONE
                reasoning = f"Potential memory leak ({severity_score:.2f}). Monitoring pattern."
        
        elif anomaly.anomaly_type == AnomalyType.LATENCY_SURGE:
            if severity_score > 0.75:
                decision_type = DecisionType.MITIGATE
                action = ActionType.THROTTLE_REQUESTS
                reasoning = (
                    f"Severe latency surge ({severity_score:.2f}). "
                    "Throttling to prevent cascade."
                )
            else:
                decision_type = DecisionType.MONITOR
                action = ActionType.NONE
                reasoning = f"Latency elevated ({severity_score:.2f}). Monitoring."
        
        elif anomaly.anomaly_type == AnomalyType.ERROR_SPIKE:
            if severity_score > 0.85:
                decision_type = DecisionType.ESCALATE
                action = ActionType.BLOCK_IP
                reasoning = (
                    f"Critical error spike ({severity_score:.2f}). "
                    "Possible attack or severe service degradation. Escalating."
                )
            elif severity_score > 0.6:
                decision_type = DecisionType.MITIGATE
                action = ActionType.THROTTLE_REQUESTS
                reasoning = f"Error rate critical ({severity_score:.2f}). Throttling requests."
            else:
                decision_type = DecisionType.MONITOR
                action = ActionType.NONE
                reasoning = f"Error rate elevated ({severity_score:.2f}). Monitoring."
        
        elif anomaly.anomaly_type == AnomalyType.CORRELATED:
            if severity_score > 0.8:
                decision_type = DecisionType.ESCALATE
                action = ActionType.RESTART_SERVICE
                reasoning = (
                    f"Correlated multi-metric anomaly ({severity_score:.2f}). "
                    "Likely cascading failure. Immediate escalation."
                )
            else:
                decision_type = DecisionType.MITIGATE
                action = ActionType.THROTTLE_REQUESTS
                reasoning = f"Multiple metrics anomalous ({severity_score:.2f}). Mitigation needed."
        
        else:
            decision_type = DecisionType.MONITOR
            action = ActionType.NONE
            reasoning = f"Anomaly detected ({severity_score:.2f}). Continuing monitoring."
        
        # 🔥 Learning-based action override
            recommended_action = self.learning_memory.get_recommended_action(
            anomaly.anomaly_type
        )

        if recommended_action:
            logger.info(
                f"Learning override: Using historically effective action {recommended_action}"
            )
            action = recommended_action

        return Decision(
            timestamp=datetime.utcnow(),
            decision_type=decision_type,
            action=action,
            severity_score=severity_score,
            reasoning=reasoning,
            confidence=anomaly.confidence,
        )
    
    def should_escalate(self, decision: Decision) -> bool:
        """Determine if decision requires escalation"""
        return decision.decision_type == DecisionType.ESCALATE
    
    def should_mitigate(self, decision: Decision) -> bool:
        """Determine if decision requires mitigation"""
        return decision.decision_type == DecisionType.MITIGATE
    
    def should_monitor(self, decision: Decision) -> bool:
        """Determine if decision requires monitoring"""
        return decision.decision_type == DecisionType.MONITOR
