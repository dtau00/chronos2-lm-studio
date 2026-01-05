# LM Studio Configuration Guide

This guide walks you through connecting Chronos2 to LM Studio.

## Prerequisites

1. **Chronos2 Server Running**
   - Run `start_server.bat` or `python chronos_server.py`
   - Verify it's working at http://localhost:8000/health

2. **LM Studio Installed**
   - Download from https://lmstudio.ai if not installed

## Step-by-Step Setup

### Method 1: Using LM Studio's Server Settings

1. **Start the Chronos2 Server**
   ```bash
   python chronos_server.py
   ```
   Wait for the message "Model loaded successfully!"

2. **Open LM Studio**

3. **Navigate to Server Settings**
   - Look for "Developer" tab, "Local Server", or "Settings"
   - Different LM Studio versions may have different UI

4. **Add External/Custom Server** (if supported)
   - Click "Add Server" or similar option
   - Enter these details:
     - **Name**: Chronos2 Time Series
     - **Base URL**: http://localhost:8000/v1
     - **API Key**: (not required, can leave blank or use "sk-dummy")

5. **Select the Model**
   - In the chat interface, select "Chronos2" or "amazon/chronos-t5-small"
   - Start chatting!

### Method 2: Using LM Studio as OpenAI Client

If LM Studio doesn't support external servers directly, you can:

1. **Use the API directly** with any OpenAI-compatible client
2. **Example with Python**:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="not-needed"
)

response = client.chat.completions.create(
    model="amazon/chronos-t5-small",
    messages=[
        {"role": "user", "content": "[10, 12, 11, 15, 14, 16, 18, 17, 19, 21]"}
    ]
)

print(response.choices[0].message.content)
```

### Method 3: Direct API Testing

Use the test script provided:

```bash
python test_chronos.py
```

Or use curl:

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "amazon/chronos-t5-small",
    "messages": [
      {"role": "user", "content": "[100, 110, 105, 120, 115, 125, 130]"}
    ]
  }'
```

## Chat Examples

### Simple Forecast
```
You: [120, 135, 128, 145, 142, 155, 160, 148, 165, 172]

Chronos2: **Chronos2 Forecast Results**

Historical data points: 10
Forecast horizon: 12 steps

**Forecast (median prediction):**
  Step 1: 175.234 (90% CI: [168.123, 182.456])
  Step 2: 178.567 (90% CI: [169.234, 187.890])
  ...
```

### With Custom Parameters
First message (system):
```
prediction_length: 6
```

Second message (user):
```
Monthly revenue: 15000, 16200, 15800, 17200, 18500, 19200
```

### CSV Format
```
You: 10.5, 11.2, 10.8, 12.1, 11.9, 12.5, 13.2, 12.8, 13.5, 14.1

Chronos2: [Returns forecast with confidence intervals]
```

## Troubleshooting

### "Cannot connect to server"
- Ensure `chronos_server.py` is running
- Check if port 8000 is available
- Try accessing http://localhost:8000/health in a browser

### "Model not loaded"
- Wait for the server to finish loading (can take 1-2 minutes first time)
- Check the server console for error messages
- Ensure you have internet connection (first run downloads ~200MB)

### LM Studio can't find the model
- Verify the base URL is exactly: `http://localhost:8000/v1` (note the `/v1`)
- Try restarting LM Studio
- Check that the model name matches: `amazon/chronos-t5-small`

### Forecasts look wrong
- Chronos2 is designed for time series data (sequential numerical values)
- Ensure your data is in chronological order
- More historical data = better forecasts (minimum 10-20 points recommended)
- The model works best with regular patterns (daily, weekly, monthly data)

## Advanced Configuration

### Change Model Size

Edit [chronos_server.py](chronos_server.py#L26) and change:

```python
model_name = "amazon/chronos-t5-base"  # or tiny, mini, small, large
```

Restart the server.

### Change Port

Edit [chronos_server.py](chronos_server.py) last line:

```python
uvicorn.run(app, host="0.0.0.0", port=8080)  # Use port 8080 instead
```

Update your LM Studio base URL to: `http://localhost:8080/v1`

### Adjust Forecast Parameters

In your chat, start with system messages:

```
System: prediction_length: 24
System: num_samples: 50
```

Then send your time series data.

## What Can You Ask Chronos2?

Chronos2 is specialized for time series forecasting. Good use cases:

- Sales forecasting
- Stock price prediction
- Weather patterns
- Resource usage prediction
- Demand forecasting
- Trend analysis

It's NOT a general chatbot - it only does time series prediction!

## Performance Notes

- **First run**: Downloads model (~200MB), takes 1-2 minutes
- **Subsequent runs**: Loads from cache, ~30 seconds
- **GPU**: Significantly faster if you have CUDA-compatible GPU
- **CPU**: Works fine, just slower (5-10 seconds per forecast)

## Need Help?

Check the main [README.md](README.md) for more information or review the [chronos_server.py](chronos_server.py) source code.
