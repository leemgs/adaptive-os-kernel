from fastapi import FastAPI
from pydantic import BaseModel, Field, conint
from typing import Literal
from ..kb.kb import SemanticKB
from ..llm.engine import recommend
from ..safety.runtime import SafetyRuntime

app = FastAPI(title='KernelGPT API')

NonnegativeInt = conint(strict=True, ge=0)

class Req(BaseModel):
    workload: Literal["web", "oltp", "streaming", "sensor"]
    runqueue_depth: NonnegativeInt = 4
    ctx_switches: NonnegativeInt = 800
    latency_ms: NonnegativeInt = 12
    numa_imbalance: float = Field(0.2, ge=0, le=1)
    io_wait_ms: NonnegativeInt = 6

@app.post('/recommend')
def do_recommend(req: Req):
    kb = SemanticKB()
    retrieved = kb.retrieve(req.workload)
    telemetry = req.model_dump() if hasattr(req, 'model_dump') else req.dict()
    out = recommend(req.workload, telemetry, retrieved)
    guard = SafetyRuntime().canary_and_apply(req.workload, out['recommendations'])
    return {'advice': out, 'guardrails': guard}
