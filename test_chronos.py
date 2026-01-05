#!/usr/bin/env python3
"""
Test script for Chronos2 server
Tests the API endpoints and forecasting functionality
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("Testing health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_list_models():
    """Test list models endpoint"""
    print("Testing list models endpoint...")
    response = requests.get(f"{BASE_URL}/v1/models")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_forecast():
    """Test forecasting with sample data"""
    print("Testing forecast with sample time series...")

    # Sample time series data (e.g., monthly sales)
    time_series = [120, 135, 128, 145, 142, 155, 160, 148, 165, 172, 168, 180]

    payload = {
        "model": "amazon/chronos-t5-small",
        "messages": [
            {
                "role": "system",
                "content": "prediction_length: 6"
            },
            {
                "role": "user",
                "content": json.dumps(time_series)
            }
        ],
        "temperature": 1.0
    }

    response = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        message = result["choices"][0]["message"]["content"]
        print("Forecast Result:")
        print(message)
    else:
        print(f"Error: {response.text}")
    print()

def test_csv_input():
    """Test with CSV-style input"""
    print("Testing forecast with CSV input...")

    payload = {
        "model": "amazon/chronos-t5-small",
        "messages": [
            {
                "role": "user",
                "content": "10.5, 11.2, 10.8, 12.1, 11.9, 12.5, 13.2, 12.8"
            }
        ]
    }

    response = requests.post(f"{BASE_URL}/v1/chat/completions", json=payload)
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        result = response.json()
        message = result["choices"][0]["message"]["content"]
        print("Forecast Result:")
        print(message)
    else:
        print(f"Error: {response.text}")
    print()

if __name__ == "__main__":
    print("=" * 60)
    print("Chronos2 Server Test Suite")
    print("=" * 60)
    print()

    try:
        test_health()
        test_list_models()
        test_forecast()
        test_csv_input()

        print("=" * 60)
        print("All tests completed!")
        print("=" * 60)

    except requests.exceptions.ConnectionError:
        print("ERROR: Cannot connect to server.")
        print("Make sure the Chronos2 server is running on http://localhost:8000")
        print("Start it with: python chronos_server.py")
    except Exception as e:
        print(f"ERROR: {str(e)}")
