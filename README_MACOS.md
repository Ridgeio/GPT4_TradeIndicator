# Option Alpha Webhook Integration - macOS Setup

## Quick Start

Your OpenAI API key has been configured. To complete the setup and run the application:

1. **Get a NewsAPI key** (required for fetching market news):
   - Sign up at https://newsapi.org/register
   - Get your free API key
   - Update the `NEWS_API_KEY` in the `.env` file

2. **Configure Option Alpha webhooks**:
   - Get your webhook URLs from Option Alpha
   - Update `TRADE_URL` and `NO_TRADE_URL` in the `.env` file

3. **Run the application**:
   ```bash
   ./run.sh
   ```

## Files Created

- **`.env`** - Contains your API keys and webhook URLs (already configured with OpenAI key)
- **`option_alpha_webhook_macos.py`** - macOS-compatible version using environment variables
- **`run.sh`** - Convenience script to start the application
- **`.gitignore`** - Ensures your `.env` file isn't committed to git
- **`venv/`** - Python virtual environment with all dependencies

## Manual Setup (if needed)

1. **Install dependencies**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Run the server**:
   ```bash
   source venv/bin/activate
   python option_alpha_webhook_macos.py
   ```

## Testing

Once running, you can test the endpoints:

- **Health check**: `curl http://localhost:5001/health`
- **Trigger analysis**: `curl -X POST http://localhost:5001/option_alpha_trigger`

## Automation

To run this automatically every 15 minutes, add to your crontab:
```bash
*/15 * * * * curl -X POST http://localhost:5001/option_alpha_trigger
```

## Important Notes

- The `.env` file contains sensitive API keys - keep it secure
- The server runs in debug mode by default - disable for production
- Make sure to test with small trades first before deploying to production