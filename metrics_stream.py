import asyncio
import psutil
import time
import httpx
from datetime import datetime
from models import MetricSnapshot

class MetricsStreamGenerator:

    def __init__(self, target_url="http://localhost:8000/health"):
        self.target_url = target_url
        self.request_count = 0
        self.error_count = 0

    async def measure_latency(self):
        start = time.time()
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.target_url, timeout=2)
                if response.status_code >= 400:
                    self.error_count += 1
        except:
            self.error_count += 1

        latency = (time.time() - start) * 1000
        self.request_count += 1
        return latency

    async def stream(self):
        while True:
            latency = await self.measure_latency()

            error_rate = (
                self.error_count / self.request_count
                if self.request_count > 0 else 0
            )

            metric = MetricSnapshot(
                timestamp=datetime.utcnow(),
                cpu_percent=psutil.cpu_percent(interval=None),
                memory_percent=psutil.virtual_memory().percent,
                latency_ms=latency,
                error_rate=error_rate,
                request_count=self.request_count,
            )

            yield metric
            await asyncio.sleep(1)
