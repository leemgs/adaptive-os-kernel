from fastapi import FastAPI
from pydantic import BaseModel, Field
from typing import Literal
from ..kb.kb import SemanticKB
from ..llm.engine import recommend
from ..safety.runtime import SafetyRuntime

app = FastAPI(title='KernelGPT API')

class Req(BaseModel):
    workload: Literal["web", "oltp", "streaming", "sensor"]
    runqueue_depth: int = Field(4, ge=0)
    ctx_switches: int = Field(800, ge=0)
    latency_ms: int = Field(12, ge=0)
    numa_imbalance: float = Field(0.2, ge=0, le=1)
    io_wait_ms: int = Field(6, ge=0)

@app.post('/recommend')
def do_recommend(req: Req):
    kb = SemanticKB()
    retrieved = kb.retrieve(req.workload)
    telemetry = req.model_dump() if hasattr(req, 'model_dump') else req.dict()
    out = recommend(req.workload, telemetry, retrieved)
    guard = SafetyRuntime().canary_and_apply(req.workload, out['recommendations'])
    return {'advice': out, 'guardrails': guard}
