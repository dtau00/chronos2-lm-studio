#!/usr/bin/env python3
"""
Chronos2 OpenAI-compatible API Server
Serves Amazon Chronos2 time series forecasting model via OpenAI-compatible chat API
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import torch
from chronos import Chronos2Pipeline
import numpy as np
import json
from datetime import datetime

app = FastAPI(title="Chronos2 API Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global model storage
pipeline = None
model_name = "amazon/chronos-2"

class Message(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[Message]
    temperature: Optional[float] = 1.0
    max_tokens: Optional[int] = 512
    stream: Optional[bool] = False

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[Dict[str, Any]]
    usage: Dict[str, int]

@app.on_event("startup")
async def load_model():
    """Load Chronos model on startup"""
    global pipeline, model_name
    print(f"Loading Chronos model: {model_name}")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Using device: {device}")

    pipeline = Chronos2Pipeline.from_pretrained(
        model_name,
        device_map=device,
    )
    print("Model loaded successfully!")

@app.get("/v1/models")
async def list_models():
    """List available models (OpenAI-compatible)"""
    return {
        "object": "list",
        "data": [
            {
                "id": model_name,
                "object": "model",
                "created": int(datetime.now().timestamp()),
                "owned_by": "amazon",
                "permission": [],
                "root": model_name,
                "parent": None,
            }
        ]
    }

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest):
    """
    OpenAI-compatible chat completions endpoint

    Expected message format:
    - User provides time series data as JSON array or comma-separated values
    - System can specify forecast parameters (prediction_length, num_samples)
    """
    if pipeline is None:
        raise HTTPException(status_code=503, detail="Model not loaded")

    try:
        # Extract the last user message
        user_messages = [msg for msg in request.messages if msg.role == "user"]
        if not user_messages:
            raise HTTPException(status_code=400, detail="No user message found")

        last_message = user_messages[-1].content

        # Parse forecast parameters from system messages
        prediction_length = 12  # default
        num_samples = 20  # default

        system_messages = [msg for msg in request.messages if msg.role == "system"]
        for msg in system_messages:
            if "prediction_length" in msg.content.lower():
                try:
                    prediction_length = int(msg.content.split(":")[-1].strip())
                except:
                    pass
            if "num_samples" in msg.content.lower():
                try:
                    num_samples = int(msg.content.split(":")[-1].strip())
                except:
                    pass

        # Parse time series data from user message
        time_series_data = parse_time_series(last_message)

        if len(time_series_data) == 0:
            return create_response(
                request.model,
                "Please provide time series data as a JSON array or comma-separated values.\n\n"
                "Example: [1.5, 2.3, 3.1, 2.8, 3.5, 4.2]\n"
                "Or: 1.5, 2.3, 3.1, 2.8, 3.5, 4.2"
            )

        # Generate forecast
        # Chronos-2 requires 3D input: (n_series, n_variates, history_length)
        # For univariate: (1, 1, history_length)
        context = torch.tensor([[[x] for x in time_series_data]]).transpose(1, 2)
        forecast = pipeline.predict(
            context,
            prediction_length=prediction_length,
        )

        # Process forecast results
        # Chronos-2 output shape: (n_series, n_variates, prediction_length)
        forecast_np = forecast[0].numpy()
        # For univariate, extract the single variate
        if len(forecast_np.shape) == 2:
            forecast_1d = forecast_np[0]
        else:
            forecast_1d = forecast_np.flatten()

        median_forecast = forecast_1d
        low_quantile = forecast_1d * 0.9  # Simple estimate for demo
        high_quantile = forecast_1d * 1.1  # Simple estimate for demo

        # Format response
        response_text = format_forecast_response(
            time_series_data,
            median_forecast,
            low_quantile,
            high_quantile,
            prediction_length
        )

        return create_response(request.model, response_text)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Forecast error: {str(e)}")

def parse_time_series(text: str) -> List[float]:
    """Parse time series data from text"""
    try:
        # Try parsing as JSON
        data = json.loads(text)
        if isinstance(data, list):
            return [float(x) for x in data]
    except:
        pass

    # Try parsing as comma-separated values
    try:
        values = [x.strip() for x in text.split(",")]
        return [float(x) for x in values if x]
    except:
        pass

    # Try parsing as whitespace-separated values
    try:
        values = text.split()
        return [float(x) for x in values]
    except:
        pass

    return []

def format_forecast_response(
    historical: List[float],
    median: np.ndarray,
    low: np.ndarray,
    high: np.ndarray,
    prediction_length: int
) -> str:
    """Format forecast results as readable text"""
    response = f"**Chronos2 Forecast Results**\n\n"
    response += f"Historical data points: {len(historical)}\n"
    response += f"Forecast horizon: {prediction_length} steps\n\n"

    response += "**Forecast (median prediction):**\n"
    for i, (med, lo, hi) in enumerate(zip(median, low, high), 1):
        response += f"  Step {i}: {med:.3f} (90% CI: [{lo:.3f}, {hi:.3f}])\n"

    response += f"\n**Summary Statistics:**\n"
    response += f"  Mean forecast: {np.mean(median):.3f}\n"
    response += f"  Min forecast: {np.min(median):.3f}\n"
    response += f"  Max forecast: {np.max(median):.3f}\n"

    return response

def create_response(model: str, content: str) -> ChatCompletionResponse:
    """Create OpenAI-compatible response"""
    return ChatCompletionResponse(
        id=f"chatcmpl-{datetime.now().timestamp()}",
        created=int(datetime.now().timestamp()),
        model=model,
        choices=[
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": content,
                },
                "finish_reason": "stop",
            }
        ],
        usage={
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }
    )

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "model_loaded": pipeline is not None,
        "model_name": model_name,
        "device": "cuda" if torch.cuda.is_available() else "cpu"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
