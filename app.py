import os
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# --- Initialization ---
load_dotenv()
app = Flask(__name__)
CORS(app) 

# --- Load Your API Keys ---
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY")

# --- Function to Get Stock Price ---
def get_stock_price(symbol):
    print(f"Attempting to fetch price for symbol: {symbol}")
    try:
        url = f'https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}.BSE&apikey={ALPHA_VANTAGE_API_KEY}'
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()
        if "Global Quote" in data and "05. price" in data["Global Quote"]:
            price = data["Global Quote"]["05. price"]
            change_percent = data["Global Quote"]["10. change percent"]
            return {"type": "text", "data": f"The current price of {symbol} is ₹{price}. The change today is {change_percent}."}
        else:
            return {"type": "text", "data": f"Sorry, I couldn't find the price for '{symbol}'. Please ensure it's a valid BSE stock symbol."}
    except Exception as e:
        print(f"ERROR fetching stock price for {symbol}: {e}")
        return {"type": "text", "data": "Sorry, an error occurred while fetching the price."}

# --- NEW: Function to Get Chart Data ---
def get_stock_chart_data(symbol):
    print(f"Attempting to fetch chart data for symbol: {symbol}")
    try:
        url = f'https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={symbol}.BSE&outputsize=compact&apikey={ALPHA_VANTAGE_API_KEY}'
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()

        if "Time Series (Daily)" in data:
            time_series = data["Time Series (Daily)"]
            # Get the last 30 days
            dates = list(time_series.keys())[:30]
            prices = [float(time_series[date]["4. close"]) for date in dates]
            
            # Reverse the data so the chart shows oldest to newest
            dates.reverse()
            prices.reverse()

            chart_data = {
                "symbol": symbol,
                "labels": dates,
                "prices": prices
            }
            print(f"Successfully fetched chart data for {symbol}")
            return {"type": "chart", "data": chart_data}
        else:
            print(f"API did not return valid time series for {symbol}. Response: {data}")
            return {"type": "text", "data": f"Sorry, I couldn't find historical data to create a chart for '{symbol}'."}
            
    except Exception as e:
        print(f"ERROR fetching chart data for {symbol}: {e}")
        return {"type": "text", "data": "Sorry, an error occurred while fetching chart data."}

# --- Function for General AI Questions ---
def get_ai_response(user_query):
    print(f"Sending general query to OpenRouter: '{user_query}'")
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
            json={
                "model": "google/gemini-flash-1.5",
                "messages": [
                    {"role": "system", "content": "You are 'StockVision', a helpful AI assistant for the Indian stock market. Provide clear, concise answers. Always include this disclaimer at the end of your response: '(This is not financial advice.)'"},
                    {"role": "user", "content": user_query}
                ]
            }
        )
        response.raise_for_status()
        ai_message = response.json()['choices'][0]['message']['content']
        return {"type": "text", "data": ai_message}
    except Exception as e:
        print(f"ERROR with OpenRouter: {e}")
        return {"type": "text", "data": "Sorry, an error occurred with my AI brain."}

# --- Main API Endpoint ---
@app.route('/ask', methods=['POST'])
def ask():
    user_message = request.json.get('message', '').lower()
    print(f"Received message from user: '{user_message}'")
    
    # --- Updated Logic to handle charts ---
    if user_message.startswith("chart for"):
        symbol = user_message.split("chart for")[1].strip().upper()
        bot_response = get_stock_chart_data(symbol) if symbol else {"type": "text", "data": "Please specify a stock symbol for the chart."}
    
    elif user_message.startswith("price of"):
        symbol = user_message.split("price of")[1].strip().upper()
        bot_response = get_stock_price(symbol) if symbol else {"type": "text", "data": "Please specify a stock symbol for the price."}

    else:
        bot_response = get_ai_response(user_message)

    return jsonify(bot_response)
