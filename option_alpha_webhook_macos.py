from flask import Flask, jsonify
import requests
import os
import json
from dotenv import load_dotenv
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
import sys
from colorama import init, Fore, Style, Back
import anthropic

# Initialize colorama for cross-platform colored output
init(autoreset=True)

app = Flask(__name__)

# Load environment variables
load_dotenv()

# Configure logging for file only (not console)
if not os.path.exists('logs'):
    os.makedirs('logs')

# Set up rotating file handler (max 10MB per file, keep 10 backup files)
file_handler = RotatingFileHandler('logs/trading_decisions.log', maxBytes=10240000, backupCount=10)
file_handler.setFormatter(logging.Formatter(
    '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
))
file_handler.setLevel(logging.INFO)

# Configure app logger (file only)
app.logger.addHandler(file_handler)
app.logger.setLevel(logging.INFO)

# Custom console output functions
def print_status(message, status="INFO"):
    """Print formatted status messages to console"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    if status == "SUCCESS":
        print(f"{Fore.GREEN}✓ [{timestamp}] {message}{Style.RESET_ALL}")
    elif status == "ERROR":
        print(f"{Fore.RED}✗ [{timestamp}] {message}{Style.RESET_ALL}")
    elif status == "WARNING":
        print(f"{Fore.YELLOW}⚠ [{timestamp}] {message}{Style.RESET_ALL}")
    elif status == "PROCESSING":
        print(f"{Fore.CYAN}⚙ [{timestamp}] {message}{Style.RESET_ALL}")
    elif status == "DECISION":
        print(f"{Fore.MAGENTA}🎯 [{timestamp}] {message}{Style.RESET_ALL}")
    else:
        print(f"{Fore.WHITE}ℹ [{timestamp}] {message}{Style.RESET_ALL}")

def print_header(title):
    """Print section headers"""
    print(f"\n{Fore.BLUE}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.BLUE}{title:^60}{Style.RESET_ALL}")
    print(f"{Fore.BLUE}{'='*60}{Style.RESET_ALL}")

def print_news(headlines, articles):
    """Display news in a formatted way"""
    print(f"\n{Fore.YELLOW}📰 NEWS HEADLINES:{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}{'-'*60}{Style.RESET_ALL}")
    for i, article in enumerate(articles, 1):
        title = article.get('title', 'No title')
        description = article.get('description', 'No description available')
        source = article.get('source', {}).get('name', 'Unknown source')
        
        # Color code based on potential market impact keywords
        if any(word in title.lower() for word in ['war', 'strike', 'crash', 'crisis', 'attack', 'killed']):
            title_color = Fore.RED
        elif any(word in title.lower() for word in ['fed', 'inflation', 'gdp', 'jobs', 'earnings']):
            title_color = Fore.YELLOW
        else:
            title_color = Fore.WHITE
            
        print(f"\n  {i}. {title_color}{title}{Style.RESET_ALL}")
        print(f"     {Fore.CYAN}Source: {source}{Style.RESET_ALL}")
        if description and description != 'None':
            # Wrap description text
            wrapped = description[:100] + "..." if len(description) > 100 else description
            print(f"     {Fore.WHITE}{wrapped}{Style.RESET_ALL}")

def print_gpt_analysis(model, prompt_excerpt, response, parsed_response):
    """Display GPT analysis details"""
    print(f"\n{Fore.MAGENTA}🤖 GPT ANALYSIS:{Style.RESET_ALL}")
    print(f"{Fore.MAGENTA}{'-'*60}{Style.RESET_ALL}")
    print(f"  Model: {Fore.CYAN}{model}{Style.RESET_ALL}")
    print(f"  Raw Response: {Fore.WHITE}{response[:200]}...{Style.RESET_ALL}" if len(response) > 200 else f"  Raw Response: {Fore.WHITE}{response}{Style.RESET_ALL}")
    
    if parsed_response:
        impact = parsed_response.get('impact', 'Unknown')
        confidence = parsed_response.get('confidence', 'Unknown')
        explanation = parsed_response.get('explanation', 'No explanation provided')
        
        # Color code the impact
        if impact.lower() == 'yes':
            impact_display = f"{Fore.RED}YES - Volatility Expected{Style.RESET_ALL}"
        elif impact.lower() == 'no':
            impact_display = f"{Fore.GREEN}NO - Market Stable{Style.RESET_ALL}"
        else:
            impact_display = f"{Fore.YELLOW}UNKNOWN{Style.RESET_ALL}"
            
        # Color code confidence
        if confidence.lower() == 'high':
            conf_display = f"{Fore.RED}HIGH{Style.RESET_ALL}"
        else:
            conf_display = f"{Fore.YELLOW}LOW{Style.RESET_ALL}"
            
        print(f"\n  {Fore.WHITE}Parsed Analysis:{Style.RESET_ALL}")
        print(f"    • Impact: {impact_display}")
        print(f"    • Confidence: {conf_display}")
        print(f"    • Explanation: {Fore.WHITE}{explanation}{Style.RESET_ALL}")

# Get configuration from environment variables
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY')
NEWS_API_KEY = os.getenv('NEWS_API_KEY')
trade_url = os.getenv('TRADE_URL')
no_trade_url = os.getenv('NO_TRADE_URL')

# Startup messages
print_header("OPTION ALPHA WEBHOOK INTEGRATION")
print_status("Starting up...", "PROCESSING")

# Validate configuration
if not OPENAI_API_KEY and not ANTHROPIC_API_KEY:
    print_status("No AI API keys found (need either OPENAI_API_KEY or ANTHROPIC_API_KEY)", "ERROR")
    app.logger.error("No AI API keys found in environment variables")
    raise ValueError("No AI API keys found (need either OPENAI_API_KEY or ANTHROPIC_API_KEY)")

if OPENAI_API_KEY:
    print_status("OpenAI API key configured", "SUCCESS")
if ANTHROPIC_API_KEY:
    print_status("Anthropic API key configured (fallback)", "SUCCESS")
if not NEWS_API_KEY:
    print_status("NEWS_API_KEY not found in environment variables", "ERROR")
    app.logger.error("NEWS_API_KEY not found in environment variables")
    raise ValueError("NEWS_API_KEY not found in environment variables")
if not trade_url or not no_trade_url:
    print_status("Webhook URLs not properly configured", "ERROR")
    app.logger.error("Webhook URLs not properly configured in environment variables")
    raise ValueError("Webhook URLs not properly configured in environment variables")

print_status("Configuration loaded successfully", "SUCCESS")
print_status(f"Trade webhook configured", "INFO")
print_status(f"No-Trade webhook configured", "INFO")

app.logger.info("Configuration loaded successfully")
app.logger.info(f"Trade URL configured: {trade_url[:50]}...")
app.logger.info(f"No-Trade URL configured: {no_trade_url[:50]}...")

API_URL = "https://api.openai.com/v1/chat/completions"
NEWS_API_URL = "https://newsapi.org/v2/top-headlines"
GPT_MODEL = "gpt-4-turbo"  # Make model visible

def fetch_breaking_news():
    """Fetches the latest general news headlines and descriptions from newsapi.org."""
    print_status("Fetching breaking news from NewsAPI...", "PROCESSING")
    app.logger.info("Fetching breaking news from NewsAPI...")
    
    params = {
        'apiKey': NEWS_API_KEY,
        'language': 'en',
        'sortBy': 'publishedAt',
        'pageSize': 5  # Get the top 5 headlines for context
    }
    
    try:
        response = requests.get(NEWS_API_URL, params=params)
        
        if response.status_code != 200:
            print_status(f"News API request failed (status {response.status_code})", "ERROR")
            app.logger.error(f"News API request failed with status {response.status_code}: {response.text}")
            raise Exception(f"News API request failed: {response.text}")
        
        articles = response.json().get("articles", [])
        print_status(f"Successfully fetched {len(articles)} news articles", "SUCCESS")
        app.logger.info(f"Successfully fetched {len(articles)} news articles")

        # Extract headlines and descriptions
        news_headlines = [article['title'] for article in articles]
        news_summary = "\n".join([f"- {article['title']}: {article['description']}" for article in articles])
        
        # Display news in console
        print_news(news_headlines, articles)
        
        # Log headlines for tracking
        for i, headline in enumerate(news_headlines, 1):
            app.logger.info(f"Headline {i}: {headline}")
        
        return news_headlines, news_summary if news_summary else "No breaking news available.", articles
    
    except Exception as e:
        print_status(f"Error fetching news: {str(e)}", "ERROR")
        app.logger.error(f"Error fetching news: {str(e)}")
        raise

def parse_gpt_response(response_text):
    """Clean and parse GPT response as JSON."""
    try:
        # Remove any backticks and any "json" markers, then strip whitespace
        cleaned_response = response_text.replace("```", "").replace("json", "").strip()

        # Log the cleaned response for debugging
        app.logger.debug(f"Cleaned GPT response: {cleaned_response}")

        # Attempt to parse as JSON
        parsed_response = json.loads(cleaned_response)
        print_status("Successfully parsed GPT response", "SUCCESS")
        app.logger.info("Successfully parsed GPT response")
        return parsed_response
    except json.JSONDecodeError as e:
        print_status("Failed to parse GPT response as JSON - using fallback", "WARNING")
        app.logger.warning(f"Failed to parse GPT response as JSON. Response was: {response_text}. Error: {e}")
        # Return a fallback to avoid triggering false positives
        return {"impact": "Unknown", "explanation": "Unable to parse ChatGPT JSON response due to formatting issues."}

def ask_anthropic(prompt):
    """Use Anthropic's Claude as a fallback when OpenAI fails"""
    print_status("Falling back to Anthropic Claude-3.5-Sonnet...", "WARNING")
    app.logger.info("Using Anthropic Claude as fallback...")
    
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        
        # Add instruction for JSON format to the prompt
        json_prompt = prompt + "\n\nIMPORTANT: Return your response as valid JSON with the following structure: {\"impact\": \"yes\" or \"no\", \"confidence\": \"high\" or \"low\", \"explanation\": \"your detailed explanation\"}"
        
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=500,
            messages=[
                {"role": "user", "content": json_prompt}
            ]
        )
        
        result_text = response.content[0].text.strip()
        print_status(f"Received response from Claude-3.5-Sonnet", "SUCCESS")
        app.logger.info(f"Received Claude response: {result_text[:100]}...")
        
        # Parse response as JSON
        parsed = parse_gpt_response(result_text)
        
        # Display analysis (reuse the same display function)
        print_gpt_analysis("Claude-3.5-Sonnet", prompt[:100], result_text, parsed)
        
        return parsed
        
    except Exception as e:
        print_status(f"Error calling Anthropic: {str(e)}", "ERROR")
        app.logger.error(f"Error calling Anthropic: {str(e)}")
        raise

def ask_gpt(prompt):
    """Try OpenAI first, fall back to Anthropic if it fails"""
    
    # First try OpenAI
    if OPENAI_API_KEY:
        print_status(f"Sending analysis request to OpenAI {GPT_MODEL}...", "PROCESSING")
        app.logger.info("Sending analysis request to OpenAI GPT-4...")
        
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
        data = {
            "model": GPT_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 500,
        }
        
        try:
            response = requests.post(API_URL, headers=headers, json=data)
            if response.status_code != 200:
                print_status(f"OpenAI API request failed (status {response.status_code})", "WARNING")
                app.logger.warning(f"OpenAI API request failed with status {response.status_code}: {response.text}")
                
                # Check if it's a quota error and we have Anthropic as backup
                if "insufficient_quota" in response.text and ANTHROPIC_API_KEY:
                    print_status("OpenAI quota exceeded, switching to Anthropic...", "WARNING")
                    return ask_anthropic(prompt)
                else:
                    raise Exception(f"OpenAI API request failed: {response.text}")
            
            result_text = response.json()["choices"][0]["message"]["content"].strip()
            print_status(f"Received response from {GPT_MODEL}", "SUCCESS")
            app.logger.info(f"Received GPT response: {result_text[:100]}...")
            
            # Parse response as JSON using parse_gpt_response
            parsed = parse_gpt_response(result_text)
            
            # Display full GPT analysis
            print_gpt_analysis(GPT_MODEL, prompt[:100], result_text, parsed)
            
            return parsed
        
        except Exception as e:
            if ANTHROPIC_API_KEY:
                print_status(f"OpenAI failed: {str(e)[:50]}... Trying Anthropic...", "WARNING")
                app.logger.warning(f"OpenAI failed, trying Anthropic: {str(e)}")
                return ask_anthropic(prompt)
            else:
                print_status(f"Error calling GPT: {str(e)}", "ERROR")
                app.logger.error(f"Error calling GPT: {str(e)}")
                raise
    
    # If no OpenAI key, try Anthropic directly
    elif ANTHROPIC_API_KEY:
        return ask_anthropic(prompt)
    
    else:
        raise ValueError("No AI API keys configured (neither OpenAI nor Anthropic)")

def analyze_impact(news_summary):
    print_status("Analyzing market impact of news...", "PROCESSING")
    app.logger.info("Analyzing market impact of news...")
    
    # Refined prompt focusing on volatility and confidence in prediction
    prompt = (
        f"The following is a summary of recent breaking news events:\n{news_summary}\n\n"
        "Please determine if any of these events are likely to increase market volatility in the S&P 500 index (SPX) "
        "by more than 1.5 basis points. Focus on assessing conditions that disrupt a stable market, such as major geopolitical events, "
        "unexpected macroeconomic announcements, or policy decisions.\n\n"
        "When responding, consider:\n"
        "- Historical impact of similar events on SPX volatility.\n"
        "- Likelihood of influencing investor sentiment or causing significant price fluctuations.\n"
        "- Severity and unexpected nature of the event.\n\n"
        "Provide your response in JSON format, including a confidence level:\n"
        "{\"impact\": \"Yes\" or \"No\", \"confidence\": \"High\" or \"Low\", \"explanation\": \"Brief explanation here.\"}"
    )
    return ask_gpt(prompt)

def is_trade_recommended(impact_analysis):
    impact = impact_analysis.get("impact", "").lower()
    confidence = impact_analysis.get("confidence", "").lower()
    
    # Log the decision logic
    app.logger.info(f"GPT Analysis - Impact: {impact}, Confidence: {confidence}")
    app.logger.info(f"Explanation: {impact_analysis.get('explanation', 'No explanation')}")
    
    # Only pause trading if both impact is "Yes" and confidence is "High"
    trade_recommended = not (impact == "yes" and confidence == "high")
    
    print(f"\n{Fore.YELLOW}{'='*60}{Style.RESET_ALL}")
    if trade_recommended:
        print_status("TRADING RECOMMENDED - Market conditions appear stable", "DECISION")
        app.logger.info("DECISION: Trading recommended - market conditions appear stable")
    else:
        print_status("TRADING PAUSED - High confidence volatility detected", "DECISION")
        app.logger.info("DECISION: Trading NOT recommended - high confidence volatility detected")
    print(f"{Fore.YELLOW}{'='*60}{Style.RESET_ALL}\n")
    
    return trade_recommended

def trigger_option_alpha(url):
    # Determine webhook type based on which URL is being called
    if url == trade_url:
        webhook_type = "TRADE"
    elif url == no_trade_url:
        webhook_type = "NO-TRADE"
    else:
        webhook_type = "UNKNOWN"
    
    print_status(f"Triggering {webhook_type} webhook...", "PROCESSING")
    app.logger.info(f"Triggering {webhook_type} webhook: {url[:50]}...")
    
    try:
        response = requests.post(url)
        if response.status_code == 200:
            print_status(f"Successfully triggered {webhook_type} webhook", "SUCCESS")
            app.logger.info(f"Successfully triggered {webhook_type} webhook (status: {response.status_code})")
        else:
            print_status(f"{webhook_type} webhook returned status {response.status_code}", "WARNING")
            app.logger.warning(f"{webhook_type} webhook returned status {response.status_code}: {response.text}")
        return response.status_code == 200
    except Exception as e:
        print_status(f"Error triggering {webhook_type} webhook: {str(e)}", "ERROR")
        app.logger.error(f"Error triggering {webhook_type} webhook: {str(e)}")
        return False

@app.route("/option_alpha_trigger", methods=["GET", "POST"])
def option_alpha_trigger():
    request_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    print_header(f"NEW ANALYSIS REQUEST - ID: {request_id}")
    app.logger.info(f"="*50)
    app.logger.info(f"New analysis request started (ID: {request_id})")
    
    try:
        # Step 1: Fetch breaking news headlines and summary
        news_headlines, news_summary, articles = fetch_breaking_news()
        
        # Step 2: Analyze impact of breaking news on SPX
        impact_analysis = analyze_impact(news_summary)
        
        # Step 3: Get explanation for the output and determine trading action
        explanation = impact_analysis.get("explanation", "No explanation provided.")
        if is_trade_recommended(impact_analysis):
            # If GPT suggests stability, trigger trade URL
            success = trigger_option_alpha(trade_url)
            message = "Market conditions are stable; trading triggered." if success else "Failed to trigger trading."
            print_status(f"Final result: {message}", "SUCCESS" if success else "ERROR")
            app.logger.info(f"Final result: {message}")
        else:
            # If GPT suggests high-confidence volatility, trigger no-trade URL
            success = trigger_option_alpha(no_trade_url)
            message = "High confidence of volatility detected; trading paused." if success else "Failed to trigger no-trade."
            print_status(f"Final result: {message}", "SUCCESS" if success else "ERROR")
            app.logger.info(f"Final result: {message}")

        # Log summary
        print_header(f"ANALYSIS COMPLETE - {message}")
        app.logger.info(f"Analysis complete (ID: {request_id}) - {message}")
        app.logger.info(f"="*50)

        # Output the result message, including news and GPT explanation
        return jsonify({
            "status": "success",
            "message": message,
            "news_headlines": news_headlines,
            "news_summary": news_summary,
            "gpt_explanation": explanation,
            "request_id": request_id
        }), 200
    except Exception as e:
        print_status(f"Error in analysis: {str(e)}", "ERROR")
        print_header("ANALYSIS FAILED")
        app.logger.error(f"Error in analysis (ID: {request_id}): {str(e)}")
        app.logger.info(f"="*50)
        return jsonify({"status": "error", "message": str(e), "request_id": request_id}), 500

@app.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint to verify the app is running and properly configured."""
    config_status = {
        "openai_configured": bool(OPENAI_API_KEY),
        "news_api_configured": bool(NEWS_API_KEY),
        "webhooks_configured": bool(trade_url and no_trade_url)
    }
    
    app.logger.debug("Health check requested")
    
    return jsonify({
        "status": "healthy",
        "configuration": config_status
    }), 200

@app.route("/logs", methods=["GET"])
def view_recent_logs():
    """View the last 50 lines of the log file."""
    try:
        log_file = 'logs/trading_decisions.log'
        if os.path.exists(log_file):
            with open(log_file, 'r') as f:
                lines = f.readlines()
                recent_logs = lines[-50:] if len(lines) > 50 else lines
                return jsonify({
                    "status": "success",
                    "log_entries": len(recent_logs),
                    "logs": recent_logs
                }), 200
        else:
            return jsonify({"status": "error", "message": "Log file not found"}), 404
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    print_status("Starting Flask application on port 5001...", "PROCESSING")
    print_status("Ready! Waiting for triggers...\n", "SUCCESS")
    print(f"{Fore.CYAN}Endpoints:{Style.RESET_ALL}")
    print(f"  • Health: http://localhost:5001/health")
    print(f"  • Trigger: http://localhost:5001/option_alpha_trigger")
    print(f"  • Logs: http://localhost:5001/logs")
    print(f"\n{Fore.YELLOW}Press CTRL+C to stop{Style.RESET_ALL}\n")
    
    app.logger.info("Starting Flask application on port 5001...")
    
    # Suppress Flask's default logging to avoid duplication
    import logging as base_logging
    base_logging.getLogger('werkzeug').setLevel(base_logging.ERROR)
    
    app.run(port=5001, debug=False)  # Turn off debug to reduce clutter