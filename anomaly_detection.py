from sklearn.ensemble import IsolationForest
import numpy as np
from datetime import datetime
from typing import List, Optional
from collections import deque
from models import MetricSnapshot, AnomalyDetection, AnomalyType
from utils import (
    logger,
    calculate_rolling_mean,
    calculate_rolling_std,
    calculate_zscore,
    detect_memory_leak_pattern,
    severity_from_zscore,
    correlation_coefficient,
)
from config import settings


class AnomalyDetector:
    """Real-time anomaly detection engine"""
    
    def __init__(self, window_size: int = 30):
        self.window_size = window_size
        
        # Rolling windows for each metric
        self.cpu_history: deque = deque(maxlen=window_size)
        self.memory_history: deque = deque(maxlen=window_size)
        self.latency_history: deque = deque(maxlen=window_size)
        self.error_history: deque = deque(maxlen=window_size)
        
        # Baseline calculations
        self.cpu_baseline: Optional[float] = None
        self.memory_baseline: Optional[float] = None
        self.latency_baseline: Optional[float] = None
        self.error_baseline: Optional[float] = None
        
        logger.info(f"AnomalyDetector initialized with window_size={window_size}")
        
        from sklearn.ensemble import IsolationForest
        self.model = IsolationForest(
            contamination=0.05,
            random_state=42
        )

        self.training_data = []
        self.model_trained = False

        self.last_ml_alert_time = None
        self.ml_cooldown_seconds = 10


    
    def detect(self, metric: MetricSnapshot) -> List[AnomalyDetection]:

    # Prepare feature vector
        features = [
            metric.cpu_percent,
            metric.memory_percent,
            metric.latency_ms,
            metric.error_rate
        ]

    # Collect training data
        self.training_data.append(features)

    # Train model after collecting enough samples
        if len(self.training_data) >= 50 and not self.model_trained:
            self.model.fit(self.training_data)
            self.model_trained = True
            print("✅ Isolation Forest Model Trained")

    # If not trained yet, skip detection
        if not self.model_trained:
            return []

    # Predict anomaly
        prediction = self.model.predict([features])

        from datetime import datetime
        if prediction[0] == -1:

            now = datetime.utcnow()

            if self.last_ml_alert_time:
                diff = (now - self.last_ml_alert_time).total_seconds()
                if diff < self.ml_cooldown_seconds:
                    return []

            self.last_ml_alert_time = now
            print("🚨 ML Anomaly Detected")

            return [AnomalyDetection(
                timestamp=metric.timestamp,
                anomaly_type=AnomalyType.CORRELATED,
                detected=True,
                severity=0.7,
                confidence=0.9,
                affected_metrics=["cpu_percent", "memory_percent", "latency_ms", "error_rate"],
                baseline_value=None,
                current_value=metric.cpu_percent,
                    z_score=None,
            explanation="Isolation Forest detected anomaly in system metrics"
            )]

        return []

    
    def _detect_cpu_spike(self, metric: MetricSnapshot) -> Optional[AnomalyDetection]:
        """Detect CPU sustained spike"""
        
        if self.cpu_baseline is None or len(self.cpu_history) < 5:
            return None
        
        cpu_std = calculate_rolling_std(list(self.cpu_history), self.window_size)
        zscore = calculate_zscore(metric.cpu_percent, self.cpu_baseline, cpu_std)
        
        if zscore < settings.zscore_threshold:
            return None
        
        # Check for sustained elevation (not just a spike)
        recent_avg = calculate_rolling_mean(list(self.cpu_history)[-10:], 10)
        if recent_avg is None or recent_avg < self.cpu_baseline + 15:
            return None
        
        severity = severity_from_zscore(zscore, settings.zscore_threshold)
        confidence = min(1.0, zscore / 5.0)
        
        logger.warning(
            f"CPU spike detected: {metric.cpu_percent}% (baseline: {self.cpu_baseline:.1f}%, "
            f"z-score: {zscore:.2f}, severity: {severity:.2f})"
        )
        
        return AnomalyDetection(
            timestamp=metric.timestamp,
            anomaly_type=AnomalyType.CPU_SPIKE,
            detected=True,
            severity=severity,
            confidence=confidence,
            affected_metrics=["cpu_percent"],
            baseline_value=self.cpu_baseline,
            current_value=metric.cpu_percent,
            z_score=zscore,
            explanation=f"CPU usage elevated to {metric.cpu_percent:.1f}% from baseline "
                        f"{self.cpu_baseline:.1f}%. Z-score: {zscore:.2f}",
        )
    
    def _detect_memory_leak(self, metric: MetricSnapshot) -> Optional[AnomalyDetection]:
        """Detect memory leak pattern (monotonic growth)"""
        
        if self.memory_baseline is None or len(self.memory_history) < 20:
            return None
        
        # Check for leak pattern
        if not detect_memory_leak_pattern(list(self.memory_history), self.window_size):
            return None
        
        # Verify significant growth
        early_avg = calculate_rolling_mean(list(self.memory_history)[:10], 10)
        current_avg = calculate_rolling_mean(list(self.memory_history)[-10:], 10)
        
        if early_avg is None or current_avg is None:
            return None
        
        growth_rate = (current_avg - early_avg) / (early_avg + 0.1)
        
        if growth_rate < settings.memory_leak_threshold:
            return None
        
        severity = min(1.0, growth_rate)
        confidence = min(1.0, (growth_rate / settings.memory_leak_threshold) * 0.8)
        
        logger.warning(
            f"Memory leak pattern detected: {current_avg:.1f}% (growth rate: {growth_rate:.2%})"
        )
        
        return AnomalyDetection(
            timestamp=metric.timestamp,
            anomaly_type=AnomalyType.MEMORY_LEAK,
            detected=True,
            severity=severity,
            confidence=confidence,
            affected_metrics=["memory_percent"],
            baseline_value=self.memory_baseline,
            current_value=metric.memory_percent,
            z_score=None,
            explanation=f"Memory monotonic growth detected. Current: {metric.memory_percent:.1f}%, "
                        f"growth rate: {growth_rate:.2%}",
        )
    
    def _detect_latency_surge(self, metric: MetricSnapshot) -> Optional[AnomalyDetection]:
        """Detect latency surge"""
        
        if self.latency_baseline is None or len(self.latency_history) < 5:
            return None
        
        latency_std = calculate_rolling_std(list(self.latency_history), self.window_size)
        zscore = calculate_zscore(metric.latency_ms, self.latency_baseline, latency_std)
        
        if zscore < settings.zscore_threshold:
            return None
        
        # Also check against absolute threshold
        if metric.latency_ms < settings.latency_threshold_ms:
            return None
        
        severity = severity_from_zscore(zscore, settings.zscore_threshold)
        confidence = min(1.0, zscore / 4.0)
        
        logger.warning(
            f"Latency surge detected: {metric.latency_ms:.1f}ms (baseline: {self.latency_baseline:.1f}ms, "
            f"z-score: {zscore:.2f})"
        )
        
        return AnomalyDetection(
            timestamp=metric.timestamp,
            anomaly_type=AnomalyType.LATENCY_SURGE,
            detected=True,
            severity=severity,
            confidence=confidence,
            affected_metrics=["latency_ms"],
            baseline_value=self.latency_baseline,
            current_value=metric.latency_ms,
            z_score=zscore,
            explanation=f"Latency surged to {metric.latency_ms:.1f}ms from baseline "
                        f"{self.latency_baseline:.1f}ms. Z-score: {zscore:.2f}",
        )
    
    def _detect_error_spike(self, metric: MetricSnapshot) -> Optional[AnomalyDetection]:
        """Detect error rate explosion"""
        
        if self.error_baseline is None or len(self.error_history) < 5:
            return None
        
        error_std = calculate_rolling_std(list(self.error_history), self.window_size)
        zscore = calculate_zscore(metric.error_rate, self.error_baseline, error_std)
        
        if zscore < settings.zscore_threshold:
            return None
        
        # Also check against absolute threshold
        if metric.error_rate < settings.error_rate_threshold:
            return None
        
        severity = severity_from_zscore(zscore, settings.zscore_threshold)
        confidence = min(1.0, zscore / 3.5)
        
        logger.warning(
            f"Error rate spike detected: {metric.error_rate:.4f} (baseline: {self.error_baseline:.4f}, "
            f"z-score: {zscore:.2f})"
        )
        
        return AnomalyDetection(
            timestamp=metric.timestamp,
            anomaly_type=AnomalyType.ERROR_SPIKE,
            detected=True,
            severity=severity,
            confidence=confidence,
            affected_metrics=["error_rate"],
            baseline_value=self.error_baseline,
            current_value=metric.error_rate,
            z_score=zscore,
            explanation=f"Error rate increased to {metric.error_rate:.4f} from baseline "
                        f"{self.error_baseline:.4f}. Z-score: {zscore:.2f}",
        )
    
    def _detect_correlated_anomaly(
        self,
        metric: MetricSnapshot,
        detected_anomalies: List[AnomalyDetection],
    ) -> Optional[AnomalyDetection]:
        """Detect correlated anomalies (e.g., CPU + latency)"""
        
        anomaly_types = {a.anomaly_type for a in detected_anomalies}
        
        # CPU + Latency correlation
        if (AnomalyType.CPU_SPIKE in anomaly_types and
            AnomalyType.LATENCY_SURGE in anomaly_types):
            
            cpu_correlation = correlation_coefficient(
                list(self.cpu_history)[-15:],
                list(self.latency_history)[-15:]
            )
            
            if cpu_correlation > 0.6:
                severity = max(a.severity for a in detected_anomalies) * 1.1
                severity = min(1.0, severity)
                
                logger.warning(
                    f"Correlated anomaly detected: CPU + Latency surge "
                    f"(correlation: {cpu_correlation:.2f})"
                )
                
                return AnomalyDetection(
                    timestamp=metric.timestamp,
                    anomaly_type=AnomalyType.CORRELATED,
                    detected=True,
                    severity=severity,
                    confidence=0.9,
                    affected_metrics=["cpu_percent", "latency_ms"],
                    baseline_value=None,
                    current_value=metric.cpu_percent,
                    z_score=None,
                    explanation=f"Multiple correlated anomalies detected: CPU spike and "
                                f"latency surge (correlation: {cpu_correlation:.2f})",
                )
        
        return None
