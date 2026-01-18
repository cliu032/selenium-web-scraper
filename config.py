# Configuration settings for the scraper

# Browser settings
HEADLESS_MODE = False  # Set to True to run browser in background
WAIT_TIME = 10  # Maximum wait time for elements (seconds)
SCROLL_PAUSE = 2  # Pause between scrolls (seconds)

# Output settings
OUTPUT_DIR = "output"  # Directory to save scraped data
SCREENSHOT_DIR = "screenshots"  # Directory to save screenshots

# User agent (optional - customize if needed)
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

# Retry settings
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds

