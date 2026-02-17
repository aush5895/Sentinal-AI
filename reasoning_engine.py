from datetime import datetime
from typing import Optional
from models import AnomalyDetection, AnomalyType
from utils import logger


class ReasoningEngine:
    """Deterministic reasoning engine for anomaly explanation"""
    
    def __init__(self):
        logger.info("ReasoningEngine initialized")
    
    def explain_anomaly(self, anomaly: AnomalyDetection) -> str:
        """Generate detailed explanation for detected anomaly"""
        
        if anomaly.anomaly_type == AnomalyType.CPU_SPIKE:
            return self._explain_cpu_spike(anomaly)
        elif anomaly.anomaly_type == AnomalyType.MEMORY_LEAK:
            return self._explain_memory_leak(anomaly)
        elif anomaly.anomaly_type == AnomalyType.LATENCY_SURGE:
            return self._explain_latency_surge(anomaly)
        elif anomaly.anomaly_type == AnomalyType.ERROR_SPIKE:
            return self._explain_error_spike(anomaly)
        elif anomaly.anomaly_type == AnomalyType.CORRELATED:
            return self._explain_correlated(anomaly)
        else:
            return f"Anomaly detected: {anomaly.anomaly_type}"
    
    def _explain_cpu_spike(self, anomaly: AnomalyDetection) -> str:
        """Explain CPU spike anomaly"""
        
        if anomaly.baseline_value is None:
            baseline_str = "unknown baseline"
        else:
            increase_percent = ((anomaly.current_value - anomaly.baseline_value) /
                               (anomaly.baseline_value + 0.1) * 100)
            baseline_str = f"increased {increase_percent:.1f}% from {anomaly.baseline_value:.1f}%"
        
        zscore_str = f"(z-score: {anomaly.z_score:.2f})" if anomaly.z_score else ""
        
        reasons = [
            f"CPU sustained at {anomaly.current_value:.1f}% - {baseline_str}",
            f"Sustained elevation indicates resource-intensive workload {zscore_str}",
            f"Confidence: {anomaly.confidence:.0%}",
        ]
        
        severity_recommendation = self._severity_recommendation(anomaly.severity)
        reasons.append(f"Severity: {severity_recommendation}")
        
        return ". ".join(reasons) + "."
    
    def _explain_memory_leak(self, anomaly: AnomalyDetection) -> str:
        """Explain memory leak pattern"""
        
        if anomaly.baseline_value is None:
            baseline_str = "unknown baseline"
        else:
            growth_percent = ((anomaly.current_value - anomaly.baseline_value) /
                             (anomaly.baseline_value + 0.1) * 100)
            baseline_str = f"growth of {growth_percent:.1f}% from {anomaly.baseline_value:.1f}%"
        
        reasons = [
            f"Memory showing monotonic growth pattern at {anomaly.current_value:.1f}% - {baseline_str}",
            "Consistent upward trend indicates potential memory leak in application",
            "Process is not releasing allocated memory between cycles",
            f"Confidence: {anomaly.confidence:.0%}",
        ]
        
        if anomaly.severity > 0.7:
            reasons.append("CRITICAL: Leak will exhaust system resources if unaddressed")
        
        severity_recommendation = self._severity_recommendation(anomaly.severity)
        reasons.append(f"Severity: {severity_recommendation}")
        
        return ". ".join(reasons) + "."
    
    def _explain_latency_surge(self, anomaly: AnomalyDetection) -> str:
        """Explain latency surge anomaly"""
        
        if anomaly.baseline_value is None:
            baseline_str = "unknown baseline"
        else:
            increase_percent = ((anomaly.current_value - anomaly.baseline_value) /
                               (anomaly.baseline_value + 0.1) * 100)
            baseline_str = f"increased {increase_percent:.1f}% from {anomaly.baseline_value:.1f}ms"
        
        zscore_str = f"(z-score: {anomaly.z_score:.2f})" if anomaly.z_score else ""
        
        reasons = [
            f"Request latency at {anomaly.current_value:.1f}ms - {baseline_str} {zscore_str}",
            "Elevated latency typically caused by: high CPU load, memory pressure, "
            "network degradation, or backend bottleneck",
            "Users experiencing slow application response",
            f"Confidence: {anomaly.confidence:.0%}",
        ]
        
        severity_recommendation = self._severity_recommendation(anomaly.severity)
        reasons.append(f"Severity: {severity_recommendation}")
        
        return ". ".join(reasons) + "."
    
    def _explain_error_spike(self, anomaly: AnomalyDetection) -> str:
        """Explain error rate spike"""
        
        if anomaly.baseline_value is None:
            baseline_str = "unknown baseline"
        else:
            increase_percent = ((anomaly.current_value - anomaly.baseline_value) /
                               (anomaly.baseline_value + 0.0001) * 100)
            baseline_str = f"increased {increase_percent:.1f}% from {anomaly.baseline_value:.4f}"
        
        zscore_str = f"(z-score: {anomaly.z_score:.2f})" if anomaly.z_score else ""
        
        reasons = [
            f"Error rate at {anomaly.current_value:.4f} - {baseline_str} {zscore_str}",
            "Elevated error rate indicates application or dependency failures",
            "Likely causes: backend service degradation, database unavailability, "
            "timeout cascades, or resource exhaustion",
            f"Confidence: {anomaly.confidence:.0%}",
        ]
        
        if anomaly.severity > 0.8:
            reasons.append("CRITICAL: Error rate approaching critical threshold - "
                         "user-facing functionality severely impacted")
        
        severity_recommendation = self._severity_recommendation(anomaly.severity)
        reasons.append(f"Severity: {severity_recommendation}")
        
        return ". ".join(reasons) + "."
    
    def _explain_correlated(self, anomaly: AnomalyDetection) -> str:
        """Explain correlated anomalies"""
        
        affected = ", ".join(anomaly.affected_metrics)
        
        reasons = [
            f"Multiple correlated anomalies detected: {affected}",
            "Correlated spikes suggest systemic resource exhaustion or cascading failures",
            "When multiple metrics spike together, root cause is likely at infrastructure level",
            "Possible causes: VM overload, container resource limits, network saturation, "
            "or shared dependency failure",
            f"Confidence: {anomaly.confidence:.0%}",
        ]
        
        if anomaly.severity > 0.8:
            reasons.append("CRITICAL: Multiple system indicators failing - "
                         "immediate intervention required")
        
        severity_recommendation = self._severity_recommendation(anomaly.severity)
        reasons.append(f"Severity: {severity_recommendation}")
        
        return ". ".join(reasons) + "."
    
    def _severity_recommendation(self, severity: float) -> str:
        """Get severity level description"""
        if severity < 0.3:
            return "Low - Monitor situation"
        elif severity < 0.6:
            return "Medium - Requires attention"
        elif severity < 0.8:
            return "High - Immediate action needed"
        else:
            return "Critical - Emergency response required"
    
    def generate_recommendation(
        self,
        anomaly: AnomalyDetection,
        confidence: float,
    ) -> str:
        """Generate actionable recommendation"""
        
        if anomaly.anomaly_type == AnomalyType.CPU_SPIKE:
            if confidence > 0.85:
                return (
                    "Immediately throttle incoming requests to reduce load. "
                    "Investigate background processes and long-running queries. "
                    "Consider horizontal scaling if demand is legitimate."
                )
            else:
                return "Monitor CPU usage closely. No immediate action needed."
        
        elif anomaly.anomaly_type == AnomalyType.MEMORY_LEAK:
            if confidence > 0.85:
                return (
                    "Restart affected service to release memory. "
                    "Implement memory profiling to identify leak source. "
                    "Consider service restart schedule if leak is persistent."
                )
            else:
                return "Increase monitoring frequency for memory patterns."
        
        elif anomaly.anomaly_type == AnomalyType.LATENCY_SURGE:
            if confidence > 0.85:
                return (
                    "Throttle requests, investigate database query performance, "
                    "check backend service health. Consider caching layer activation."
                )
            else:
                return "Monitor latency metrics. Check for correlated anomalies."
        
        elif anomaly.anomaly_type == AnomalyType.ERROR_SPIKE:
            if confidence > 0.85:
                return (
                    "Immediately page on-call engineer. Check dependency health. "
                    "Block problematic IPs if under attack. "
                    "Increase error logging for diagnosis."
                )
            else:
                return "Increase error tracking and alerting sensitivity."
        
        elif anomaly.anomaly_type == AnomalyType.CORRELATED:
            return (
                "Multiple system failures detected - possible cascading failure. "
                "Isolate affected services, check shared infrastructure. "
                "Consider emergency escalation."
            )
        
        return "Investigate anomaly root cause and take appropriate action."
