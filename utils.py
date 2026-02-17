import logging
import uuid
from datetime import datetime
from typing import List, Optional


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Configure application logging"""
    logger = logging.getLogger("autopilot_ai")
    logger.setLevel(getattr(logging, log_level))
    
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    
    if not logger.handlers:
        logger.addHandler(handler)
    
    return logger


def generate_alert_id() -> str:
    """Generate unique alert identifier"""
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    unique_suffix = str(uuid.uuid4())[:8]
    return f"alert_{timestamp}_{unique_suffix}"


def calculate_rolling_mean(values: List[float], window_size: int) -> Optional[float]:
    """Calculate rolling mean of values"""
    if len(values) < window_size:
        return None if not values else sum(values) / len(values)
    return sum(values[-window_size:]) / window_size


def calculate_rolling_std(values: List[float], window_size: int) -> Optional[float]:
    """Calculate rolling standard deviation"""
    if len(values) < window_size:
        if len(values) < 2:
            return 0.0
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
    else:
        window = values[-window_size:]
        mean = sum(window) / window_size
        variance = sum((x - mean) ** 2 for x in window) / window_size
    
    return variance ** 0.5


def calculate_zscore(value: float, mean: Optional[float], std: Optional[float]) -> float:
    """Calculate Z-score for anomaly detection"""
    if std is None or std == 0 or mean is None:
        return 0.0
    return abs((value - mean) / std)


def detect_memory_leak_pattern(values: List[float], window_size: int = 20) -> bool:
    """Detect monotonic memory growth pattern"""
    if len(values) < window_size:
        return False
    
    window = values[-window_size:]
    increasing_pairs = sum(1 for i in range(len(window) - 1) if window[i+1] > window[i])
    
    # If 80% of pairs are increasing, likely a leak
    leak_threshold = window_size * 0.8
    return increasing_pairs > leak_threshold


def severity_from_zscore(zscore: float, threshold: float = 2.5) -> float:
    """Map Z-score to severity score (0-1)"""
    if zscore < threshold:
        return 0.0
    
    # Sigmoid-like mapping
    severity = min(1.0, (zscore - threshold) / (threshold * 2))
    return max(0.0, min(1.0, severity))


def severity_level_from_score(score: float) -> str:
    """Map severity score to severity level"""
    if score < 0.3:
        return "low"
    elif score < 0.6:
        return "medium"
    elif score < 0.8:
        return "high"
    else:
        return "critical"


def correlation_coefficient(x: List[float], y: List[float]) -> float:
    """Calculate Pearson correlation coefficient"""
    if len(x) < 2 or len(y) < 2 or len(x) != len(y):
        return 0.0
    
    n = len(x)
    mean_x = sum(x) / n
    mean_y = sum(y) / n
    
    numerator = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n))
    
    std_x = (sum((val - mean_x) ** 2 for val in x) / n) ** 0.5
    std_y = (sum((val - mean_y) ** 2 for val in y) / n) ** 0.5
    
    if std_x == 0 or std_y == 0:
        return 0.0
    
    denominator = std_x * std_y * n
    
    return numerator / denominator if denominator != 0 else 0.0


logger = setup_logging()
