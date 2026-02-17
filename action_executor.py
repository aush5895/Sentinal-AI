import asyncio
from datetime import datetime
from models import ActionType, ExecutionResult, Decision
from utils import logger


class ActionExecutor:
    """Executes mitigation and remediation actions"""
    
    def __init__(self):
        self.active_throttle: bool = False
        self.blocked_ips: set = set()
        self.restart_count: int = 0
        logger.info("ActionExecutor initialized")
    
    async def execute(self, decision: Decision) -> ExecutionResult:
        """Execute action from decision"""
        
        if decision.action == ActionType.NONE:
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.NONE,
                success=True,
                message="No action required",
                execution_time_ms=0.0,
            )
        
        elif decision.action == ActionType.THROTTLE_REQUESTS:
            return await self._throttle_requests(decision)
        
        elif decision.action == ActionType.RESTART_SERVICE:
            return await self._restart_service(decision)
        
        elif decision.action == ActionType.BLOCK_IP:
            return await self._block_ip(decision)
        
        elif decision.action == ActionType.INCREASE_RESOURCES:
            return await self._increase_resources(decision)
        
        else:
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=decision.action,
                success=False,
                message=f"Unknown action: {decision.action}",
                execution_time_ms=0.0,
            )
    
    async def _throttle_requests(self, decision: Decision) -> ExecutionResult:
        """Throttle incoming requests"""
        
        start_time = datetime.utcnow()
        
        try:
            if self.active_throttle:
                return ExecutionResult(
                    timestamp=datetime.utcnow(),
                    action=ActionType.THROTTLE_REQUESTS,
                    success=True,
                    message="Request throttling already active: max 1000 req/s",
                    execution_time_ms=self._elapsed_ms(start_time),
                )
            
            # Simulate throttling enablement
            self.active_throttle = True
            await asyncio.sleep(0.05)
            
            message = (
                "Request throttling enabled: rate limited to 1000 req/s, "
                "queue max size 500 requests"
            )
            
            logger.info(f"[ACTION] Throttle requests - {message}")
            
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.THROTTLE_REQUESTS,
                success=True,
                message=message,
                execution_time_ms=self._elapsed_ms(start_time),
            )
        
        except Exception as e:
            logger.error(f"[ACTION FAILED] Throttle requests - {str(e)}")
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.THROTTLE_REQUESTS,
                success=False,
                message=f"Failed to enable throttling: {str(e)}",
                execution_time_ms=self._elapsed_ms(start_time),
            )
    
    async def _restart_service(self, decision: Decision) -> ExecutionResult:
        """Restart affected service"""
        
        start_time = datetime.utcnow()
        
        try:
            # Simulate service restart with graceful shutdown
            logger.info("[ACTION] Initiating service restart...")
            await asyncio.sleep(0.1)
            
            self.restart_count += 1
            restart_id = f"restart_{self.restart_count}"
            
            # Simulate 100ms restart time
            await asyncio.sleep(0.1)
            
            message = (
                f"Service restart initiated: restart_id={restart_id}, "
                f"graceful_shutdown=true, recovery_time=100ms"
            )
            
            logger.info(f"[ACTION] Restart service - {message}")
            
            # Reset throttle on restart
            self.active_throttle = False
            
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.RESTART_SERVICE,
                success=True,
                message=message,
                execution_time_ms=self._elapsed_ms(start_time),
            )
        
        except Exception as e:
            logger.error(f"[ACTION FAILED] Restart service - {str(e)}")
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.RESTART_SERVICE,
                success=False,
                message=f"Failed to restart service: {str(e)}",
                execution_time_ms=self._elapsed_ms(start_time),
            )
    
    async def _block_ip(self, decision: Decision) -> ExecutionResult:
        """Block suspicious IP address"""
        
        start_time = datetime.utcnow()
        
        try:
            # Simulate IP blocking - in real system would interact with WAF/firewall
            import random
            suspicious_ip = f"{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}"
            
            self.blocked_ips.add(suspicious_ip)
            await asyncio.sleep(0.08)
            
            message = (
                f"IP blocked: {suspicious_ip}, "
                f"total_blocked_ips={len(self.blocked_ips)}, "
                f"firewall_rules_updated=true"
            )
            
            logger.info(f"[ACTION] Block IP - {message}")
            
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.BLOCK_IP,
                success=True,
                message=message,
                execution_time_ms=self._elapsed_ms(start_time),
            )
        
        except Exception as e:
            logger.error(f"[ACTION FAILED] Block IP - {str(e)}")
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.BLOCK_IP,
                success=False,
                message=f"Failed to block IP: {str(e)}",
                execution_time_ms=self._elapsed_ms(start_time),
            )
    
    async def _increase_resources(self, decision: Decision) -> ExecutionResult:
        """Increase allocated resources (CPU/Memory)"""
        
        start_time = datetime.utcnow()
        
        try:
            # Simulate resource scaling request
            logger.info("[ACTION] Requesting resource increase...")
            await asyncio.sleep(0.15)
            
            message = (
                "Resource scaling initiated: "
                "cpu_limit increased from 2.0 to 4.0 cores, "
                "memory_limit increased from 4GB to 8GB, "
                "estimated_provisioning_time=60s"
            )
            
            logger.info(f"[ACTION] Increase resources - {message}")
            
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.INCREASE_RESOURCES,
                success=True,
                message=message,
                execution_time_ms=self._elapsed_ms(start_time),
            )
        
        except Exception as e:
            logger.error(f"[ACTION FAILED] Increase resources - {str(e)}")
            return ExecutionResult(
                timestamp=datetime.utcnow(),
                action=ActionType.INCREASE_RESOURCES,
                success=False,
                message=f"Failed to increase resources: {str(e)}",
                execution_time_ms=self._elapsed_ms(start_time),
            )
    
    def _elapsed_ms(self, start_time: datetime) -> float:
        """Calculate elapsed time in milliseconds"""
        elapsed = (datetime.utcnow() - start_time).total_seconds()
        return elapsed * 1000
    
    def get_status(self) -> dict:
        """Get current action executor status"""
        return {
            "active_throttle": self.active_throttle,
            "blocked_ips_count": len(self.blocked_ips),
            "total_restarts": self.restart_count,
            "blocked_ips": list(self.blocked_ips),
        }
