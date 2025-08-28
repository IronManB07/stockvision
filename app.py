import os
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

# Load your API keys from the .env file
load_dotenv()
app = Flask(__name__)
CORS(app) # Allows your Wix site to communicate with this server

# --- Your API Keys ---
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY")
NEWS_API_KEY = os.getenv("NEWS_API_KEY")

# --- Function to get Stock Price ---
def get_stock_price(symbol):
    try:
        # We try both BSE and NSE symbols
        for exchange in [".BSE", ".NSE"]:
            url = f'https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}{exchange}&apikey={ALPHA_VANTAGE_API_KEY}'
            r = requests.get(url)
            data = r.json()
            if "Global Quote" in data and data["Global Quote"]:
                price = data["Global Quote"]["05. price"]
                change = data["GlobalQuote"]["10. change percent"]
                return f"The current price of {symbol} ({exchange[1:]}) is ₹{price}. The change today is {change}."
        return f"Sorry, I couldn't find the price for the symbol '{symbol}'. Please try a valid BSE or NSE symbol like RELIANCE or TCS."
    except Exception as e:
        print(f"Error fetching stock price: {e}")
        return "Sorry, there was an error retrieving the stock price."

# --- Function for AI Analysis & General Questions ---
def get_ai_response(user_query):
    try:
        # Use a powerful model from OpenRouter for general analysis
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "google/gemini-flash-1.5",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are 'MarketMind', an expert AI assistant for the Indian stock market. Your goal is to provide helpful, accurate, and concise information. If asked for an opinion or suggestion (like buy/sell/hold), you must state that this is not financial advice. Current date is August 28, 2025."
                    },
                    {
                        "role": "user",
                        "content": user_query
                    }
                ]
            }
        )
        response.raise_for_status() # Will raise an error for bad responses
        return response.json()['choices'][0]['message']['content']
    except Exception as e:
        print(f"Error with OpenRouter: {e}")
        return "Sorry, I'm having trouble connecting to my AI brain right now."

# --- Main API Endpoint for Your Wix Site to Call ---
@app.route('/ask', methods=['POST'])
def ask():
    user_message = request.json.get('message', '').lower()
    bot_response = ""

    # Simple logic to decide which function to call
    if 'price of' in user_message or 'price for' in user_message:
        try:
            # Extracts the word after "price of" or "price for"
            words = user_message.split()
            symbol_index = words.index('of') + 1 if 'of' in words else words.index('for') + 1
            symbol = words[symbol_index].upper().replace('?', '')
            bot_response = get_stock_price(symbol)
        except (ValueError, IndexError):
            bot_response = get_ai_response(user_message)
    else:
        # For everything else (sentiment, suggestions, sectors, etc.), let the powerful AI handle it
        bot_response = get_ai_response(user_message)

    return jsonify({'response': bot_response})

if __name__ == '__main__':
    # The port Render will use
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)