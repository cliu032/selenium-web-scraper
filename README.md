# Selenium Web Scraper

A Python project for web scraping using Selenium WebDriver.

## Features

- Automated browser control with Chrome
- Element waiting and interaction
- Dynamic content loading support
- Screenshot capability
- JSON data export
- Headless mode support

## Prerequisites

- Python 3.7 or higher
- Chrome browser installed

## Installation

1. Install dependencies:
```bash
pip3 install -r requirements.txt
```

**Note for macOS users**: Use `python3` and `pip3` instead of `python` and `pip`.

The `webdriver-manager` package will automatically download and manage the ChromeDriver.

## Usage

### Scraping with Logged-in Session (Pkulaw.com example)

For websites that require login, use the remote debugging method:

1. **Start Chrome with remote debugging** (in a separate terminal):
   ```bash
   ./start_chrome_for_scraping.sh
   ```
   This will open Chrome with your logged-in session.

2. **Run the scraper** (in another terminal):
   ```bash
   python3 scraper.py
   ```
   The script will automatically detect and connect to Chrome.

3. **When done**, press Ctrl+C in the Chrome terminal to close it.

### Basic Usage (Simple Scraping)

For simple websites that don't require login:
```bash
python3 scraper.py
```

**Note**: On macOS, use `python3` instead of `python`.

### Custom Scraping

You can modify `scraper.py` or create your own script:

```python
from scraper import WebScraper

scraper = WebScraper(headless=False)

try:
    scraper.navigate_to("https://example.com")
    
    # Find elements
    elements = scraper.find_elements(By.CLASS_NAME, "your-class")
    
    # Extract data
    for element in elements:
        print(element.text)
        
finally:
    scraper.close()
```

## Configuration

Edit `config.py` to customize:
- Headless mode
- Wait times
- Output directories
- User agent

## Examples

The project includes two example functions:
1. `example_scrape_quotes()` - Scrapes quotes from quotes.toscrape.com
2. `example_scrape_search_results()` - Scrapes search results from DuckDuckGo

## Notes

- Always respect robots.txt and website terms of service
- Add delays between requests to avoid overwhelming servers
- Some websites may block automated scraping
- Use headless mode for production environments

## Troubleshooting

### Python command not found (macOS)
If you get `command not found: python`, use `python3` instead:
```bash
python3 scraper.py
```

You can also create an alias in your `~/.zshrc`:
```bash
alias python=python3
alias pip=pip3
```

### "DevToolsActivePort file doesn't exist" Error
This error occurs when trying to use Chrome profiles directly. **Solution**: Use the remote debugging method instead:

1. Run `./start_chrome_for_scraping.sh` in one terminal
2. Run `python3 scraper.py` in another terminal

This method is more reliable and avoids profile conflicts.

### ChromeDriver issues
The `webdriver-manager` package should handle ChromeDriver automatically. If you encounter issues:
- Make sure Chrome browser is up to date
- Check your internet connection (needed for first-time driver download)

### Element not found errors
- Increase wait times in `config.py`
- Check if the website structure has changed
- Verify selectors are correct

