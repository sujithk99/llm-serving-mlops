from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field
from transformers import pipeline
from prometheus_client import Counter, Histogram, generate_latest
import time


app = FastAPI(
    title="LLM Serving API",
    description="API for serving a local Qwen Large Language Model",
    version="1.0.0"
)


# Allow frontend to communicate with the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Prometheus metrics
REQUEST_COUNT = Counter(
    "api_requests_total",
    "Total API Requests"
)

REQUEST_LATENCY = Histogram(
    "api_request_latency_seconds",
    "API Request Latency"
)


# Load local language model
generator = pipeline(
    "text-generation",
    model="Qwen/Qwen2.5-0.5B-Instruct"
)


# Request validation
class Request(BaseModel):
    prompt: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Prompt to send to the language model"
    )


# Response model
class ResponseModel(BaseModel):
    response: str


# Health check
@app.get(
    "/ping",
    tags=["Health"]
)
def ping():
    REQUEST_COUNT.inc()

    return {
        "status": "healthy"
    }


# LLM inference endpoint
@app.post(
    "/invocations",
    response_model=ResponseModel,
    tags=["Inference"]
)
def invoke(req: Request):

    REQUEST_COUNT.inc()

    start = time.time()

    try:

        result = generator(
            req.prompt,
            max_new_tokens=50
        )

        REQUEST_LATENCY.observe(
            time.time() - start
        )

        return {
            "response": result[0]["generated_text"]
        }

    except Exception as error:

        REQUEST_LATENCY.observe(
            time.time() - start
        )

        raise HTTPException(
            status_code=500,
            detail=f"Model inference failed: {str(error)}"
        )


# Prometheus metrics endpoint
@app.get(
    "/metrics",
    tags=["Monitoring"]
)
def metrics():

    return Response(
        generate_latest(),
        media_type="text/plain"
    )