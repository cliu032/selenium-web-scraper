from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import os
import glob
import subprocess
import shutil
import tempfile
from pathlib import Path
from typing import List, Dict, Optional


def check_chrome_running():
    """Check if Chrome browser is currently running"""
    import subprocess
    try:
        # Check for Chrome processes on macOS
        result = subprocess.run(
            ['pgrep', '-f', 'Google Chrome'],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            pids = result.stdout.strip().split('\n')
            if pids and pids[0]:
                return True, pids
        return False, []
    except Exception:
        return False, []


def find_chromedriver_path():
    """
    Find the correct chromedriver executable path.
    Fixes issue where webdriver-manager might select wrong file.
    """
    try:
        # Let webdriver-manager download/update chromedriver
        driver_path = ChromeDriverManager().install()
        
        # Check if the returned path is actually the chromedriver executable
        # Sometimes webdriver-manager returns wrong files like THIRD_PARTY_NOTICES.chromedriver
        driver_dir = os.path.dirname(driver_path)
        driver_name = os.path.basename(driver_path)
        
        # If path contains unwanted files, search for the actual chromedriver
        if 'THIRD_PARTY' in driver_path or 'LICENSE' in driver_path or not os.access(driver_path, os.X_OK):
            # Look for the actual chromedriver in the same directory
            actual_chromedriver = os.path.join(driver_dir, 'chromedriver')
            if os.path.exists(actual_chromedriver) and os.access(actual_chromedriver, os.X_OK):
                return actual_chromedriver
            
            # Search for chromedriver files in the directory
            chromedriver_files = glob.glob(os.path.join(driver_dir, 'chromedriver'))
            for file_path in chromedriver_files:
                if os.path.exists(file_path) and os.access(file_path, os.X_OK):
                    # Verify it's not a text/documentation file
                    if os.path.getsize(file_path) > 1000000:  # chromedriver should be > 1MB
                        return file_path
        
        # If the original path is valid, use it
        if os.path.exists(driver_path) and os.access(driver_path, os.X_OK):
            # Double check it's not a documentation file by size
            if os.path.getsize(driver_path) > 1000000:
                return driver_path
        
        # Fallback: search in webdriver-manager cache
        home = Path.home()
        wdm_path = home / ".wdm" / "drivers" / "chromedriver"
        if wdm_path.exists():
            for root, dirs, files in os.walk(wdm_path):
                for file in files:
                    if file == "chromedriver":
                        full_path = os.path.join(root, file)
                        if os.access(full_path, os.X_OK) and os.path.getsize(full_path) > 1000000:
                            return full_path
        
        return driver_path  # Return original path as last resort
    except Exception as e:
        print(f"Error finding chromedriver: {e}")
        return None


class WebScraper:
    def __init__(self, headless: bool = False, wait_time: int = 10, profile_path: Optional[str] = None, 
                 remote_debugging_url: Optional[str] = None):
        """
        Initialize the web scraper with Chrome driver
        
        Args:
            headless: Run browser in headless mode (no GUI)
            wait_time: Maximum wait time for elements to load
            profile_path: Path to Chrome user profile directory (e.g., for logged-in sessions)
            remote_debugging_url: URL to connect to existing Chrome instance (e.g., "http://localhost:9222")
        """
        # If connecting to existing Chrome instance, use different approach
        if remote_debugging_url:
            from selenium.webdriver.chrome.options import Options as ChromeOptions
            chrome_options = ChromeOptions()
            chrome_options.add_experimental_option("debuggerAddress", remote_debugging_url.replace("http://", ""))
            # Don't add other options when using remote debugging
        else:
            chrome_options = Options()
            if headless:
                chrome_options.add_argument("--headless")
            # Only add --no-sandbox if not using a profile (can cause issues with profiles)
            if not profile_path:
                chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--test-type")  # Helps with some Chrome issues
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Use Chrome profile if provided (skip if using remote debugging)
        if profile_path and not remote_debugging_url:
            if os.path.exists(profile_path):
                # Chrome requires user-data-dir to be the parent Chrome directory
                # and profile-directory to be just the profile folder name
                profile_path_obj = Path(profile_path)
                chrome_dir = str(profile_path_obj.parent)
                profile_name = profile_path_obj.name
                
                # Check if Chrome is running
                is_running, pids = check_chrome_running()
                if is_running:
                    print("⚠️  WARNING: Chrome browser is currently running!")
                    print(f"   Found Chrome processes: {', '.join(pids)}")
                    print("   Please close ALL Chrome windows and try again.")
                    response = input("   Continue anyway? (y/n): ")
                    if response.lower() != 'y':
                        raise Exception("Chrome is running. Please close it first.")
                
                # Remove lock files that might prevent Chrome from starting
                lock_files = [
                    Path(profile_path) / "SingletonLock",
                    Path(profile_path) / "SingletonSocket",
                    Path(profile_path) / "SingletonCookie",
                ]
                for lock_file in lock_files:
                    if lock_file.exists():
                        try:
                            lock_file.unlink()
                            print(f"   ✓ Removed lock file: {lock_file.name}")
                        except Exception as e:
                            print(f"   ⚠️  Could not remove {lock_file.name}: {e}")
                
                # Also check parent directory for lock files
                chrome_lock = Path(chrome_dir) / "SingletonLock"
                if chrome_lock.exists():
                    try:
                        chrome_lock.unlink()
                        print(f"   ✓ Removed Chrome directory lock file")
                    except:
                        pass
                
                chrome_options.add_argument(f"--user-data-dir={chrome_dir}")
                chrome_options.add_argument(f"--profile-directory={profile_name}")
                # Wait a moment for lock files to be fully released
                time.sleep(1)
                
                print(f"Using Chrome profile: {profile_path}")
                print(f"  - User data dir: {chrome_dir}")
                print(f"  - Profile directory: {profile_name}")
            else:
                print(f"Warning: Profile path not found: {profile_path}")
        
        # User agent to avoid detection (skip for remote debugging)
        if not remote_debugging_url:
            chrome_options.add_argument("user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        # Find correct chromedriver path (fixes webdriver-manager issue)
        chromedriver_path = find_chromedriver_path()
        if chromedriver_path and os.path.exists(chromedriver_path):
            print(f"Using chromedriver: {chromedriver_path}")
            service = Service(chromedriver_path)
        else:
            print("Warning: Could not find chromedriver, using webdriver-manager default")
            service = Service(ChromeDriverManager().install())
        
        try:
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.wait = WebDriverWait(self.driver, wait_time)
        except Exception as e:
            error_msg = str(e)
            if "DevToolsActivePort" in error_msg or "session not created" in error_msg.lower():
                print("\n" + "="*60)
                print("ERROR: Could not create Chrome session")
                print("="*60)
                print("\nCommon causes:")
                print("1. Chrome browser is still running - Close ALL Chrome windows")
                print("2. Profile is locked - The profile may be in use")
                print("3. Permission issues - Check profile directory permissions")
                print("\nTroubleshooting steps:")
                print("1. Quit Chrome completely (Cmd+Q on Mac)")
                print("2. Wait a few seconds for processes to fully terminate")
                print("3. Check Activity Monitor for any remaining Chrome processes")
                print("4. Try running the script again")
                print("="*60)
            raise
        
    def navigate_to(self, url: str):
        """Navigate to a specific URL"""
        print(f"Navigating to: {url}")
        self.driver.get(url)
        time.sleep(2)  # Allow page to load
        
    def find_elements(self, by: By, value: str):
        """Find elements on the page"""
        return self.driver.find_elements(by, value)
    
    def find_element(self, by: By, value: str):
        """Find a single element on the page"""
        return self.wait.until(EC.presence_of_element_located((by, value)))
    
    def wait_for_element(self, by: By, value: str, timeout: int = 10):
        """Wait for an element to be present"""
        return WebDriverWait(self.driver, timeout).until(
            EC.presence_of_element_located((by, value))
        )
    
    def scroll_to_bottom(self, pause_time: float = 2):
        """Scroll to the bottom of the page to load dynamic content"""
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        
        while True:
            # Scroll down to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(pause_time)
            
            # Calculate new scroll height and compare with last scroll height
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
    
    def get_page_source(self) -> str:
        """Get the full HTML source of the current page"""
        return self.driver.page_source
    
    def take_screenshot(self, filename: str = "screenshot.png"):
        """Take a screenshot of the current page"""
        self.driver.save_screenshot(filename)
        print(f"Screenshot saved as {filename}")
    
    def close(self):
        """Close the browser"""
        self.driver.quit()
        print("Browser closed")


def example_scrape_quotes():
    """Example: Scrape quotes from quotes.toscrape.com"""
    scraper = WebScraper(headless=False)
    
    try:
        scraper.navigate_to("http://quotes.toscrape.com/js/")
        
        # Wait for quotes to load
        scraper.wait_for_element(By.CLASS_NAME, "quote")
        
        quotes = []
        quote_elements = scraper.find_elements(By.CLASS_NAME, "quote")
        
        for quote in quote_elements:
            text = quote.find_element(By.CLASS_NAME, "text").text
            author = quote.find_element(By.CLASS_NAME, "author").text
            tags = [tag.text for tag in quote.find_elements(By.CLASS_NAME, "tag")]
            
            quotes.append({
                "text": text,
                "author": author,
                "tags": tags
            })
        
        # Save to JSON
        with open("quotes.json", "w") as f:
            json.dump(quotes, f, indent=2)
        
        print(f"Scraped {len(quotes)} quotes")
        print("Data saved to quotes.json")
        
        # Print first quote as example
        if quotes:
            print("\nExample quote:")
            print(f"Text: {quotes[0]['text']}")
            print(f"Author: {quotes[0]['author']}")
            print(f"Tags: {', '.join(quotes[0]['tags'])}")
            
    except Exception as e:
        print(f"Error occurred: {e}")
    finally:
        scraper.close()


def example_scrape_search_results():
    """Example: Scrape search results from a search engine"""
    scraper = WebScraper(headless=False)
    
    try:
        # Example: Search on DuckDuckGo
        scraper.navigate_to("https://duckduckgo.com")
        
        # Find search box and enter query
        search_box = scraper.find_element(By.NAME, "q")
        search_box.send_keys("Selenium web scraping")
        search_box.submit()
        
        # Wait for results
        time.sleep(3)
        
        # Find all result links
        results = scraper.find_elements(By.CSS_SELECTOR, "a[data-testid='result-title-a']")
        
        search_results = []
        for result in results[:10]:  # Get first 10 results
            title = result.text
            link = result.get_attribute("href")
            search_results.append({"title": title, "link": link})
        
        # Save results
        with open("search_results.json", "w") as f:
            json.dump(search_results, f, indent=2)
        
        print(f"Scraped {len(search_results)} search results")
        
    except Exception as e:
        print(f"Error occurred: {e}")
    finally:
        scraper.close()


def scrape_pkulaw(url: str, use_remote_debugging: bool = True):
    """
    Scrape content from pkulaw.com website using Chrome with remote debugging
    
    Args:
        url: URL to scrape
        use_remote_debugging: If True (default), connect to existing Chrome instance with remote debugging
    
    Note: 
    - Start Chrome with remote debugging first: ./start_chrome_for_scraping.sh
    - Or manually: /Applications/Google Chrome.app/Contents/MacOS/Google Chrome --remote-debugging-port=9222 --user-data-dir="~/Library/Application Support/Google/Chrome"
    - Then log in to the website in that Chrome window
    """
    scraper = None
    
    if use_remote_debugging:
        print("=" * 60)
        print("Using Remote Debugging Method")
        print("=" * 60)
        
        # Check if Chrome is running with remote debugging
        import urllib.request
        try:
            urllib.request.urlopen("http://localhost:9222/json", timeout=2)
            print("✓ Chrome with remote debugging detected")
        except:
            print("\n⚠️  Chrome with remote debugging not found!")
            print("\nPlease start Chrome with remote debugging:")
            print("  Run: ./start_chrome_for_scraping.sh")
            print("  Or manually:")
            print('  /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome \\')
            print('    --remote-debugging-port=9222 \\')
            print('    --user-data-dir="$HOME/Library/Application Support/Google/Chrome"')
            print("\nThen run this script again.")
            return
        
        try:
            scraper = WebScraper(headless=False, remote_debugging_url="http://localhost:9222")
            print("✓ Connected to existing Chrome instance\n")
        except Exception as e:
            print(f"Error connecting to Chrome: {e}")
            print("Make sure Chrome is running with --remote-debugging-port=9222")
            return
    else:
        # Fallback: Direct profile method (not recommended, has issues)
        print("=" * 60)
        print("Using Chrome Profile Method (Not Recommended)")
        print("=" * 60)
        print("IMPORTANT: Make sure Chrome browser is completely closed!")
        print("=" * 60)
        print("\n⚠️  This method often has issues. Use remote debugging instead.")
        print("   Set use_remote_debugging=True (default)")
        response = input("\n   Continue with profile method anyway? (y/n): ")
        if response.lower() != 'y':
            print("   Exiting. Please use remote debugging method instead.")
            return
        
        # Check if Chrome is running
        is_running, pids = check_chrome_running()
        if is_running:
            print(f"\n⚠️  WARNING: Chrome is currently running (PIDs: {', '.join(pids)})")
            print("   Please close ALL Chrome windows completely (Cmd+Q on Mac)")
            return
        
        # Try using Default profile
        default_profile = Path.home() / "Library/Application Support/Google/Chrome/Default"
        if not default_profile.exists():
            print("Error: Could not find Chrome profile. Please use remote debugging method instead.")
            return
        
        try:
            scraper = WebScraper(headless=False, profile_path=str(default_profile))
        except Exception as e:
            print(f"\n❌ Failed to start Chrome with profile: {e}")
            print("\n💡 Please use remote debugging method instead:")
            print("   1. Run: ./start_chrome_for_scraping.sh")
            print("   2. Log in to the website in that Chrome window")
            print("   3. Run this script again")
            return
    
    try:
        print(f"\nScraping: {url}")
        scraper.navigate_to(url)
        
        # Wait for page to fully load
        time.sleep(3)
        
        # Take a screenshot to verify we can see the content
        scraper.take_screenshot("pkulaw_page.png")
        
        # Try to extract main content
        # Adjust selectors based on actual page structure
        content_data = {
            "url": url,
            "title": scraper.driver.title,
            "content": None,
            "full_text": None
        }
        
        # Try to find main content area (adjust selectors as needed)
        try:
            # Common content selectors - adjust based on actual page structure
            content_selectors = [
                "main",
                ".content",
                "#content",
                ".article-content",
                ".main-content",
                "article"
            ]
            
            content_element = None
            for selector in content_selectors:
                try:
                    elements = scraper.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        content_element = elements[0]
                        break
                except:
                    continue
            
            if content_element:
                content_data["content"] = content_element.text
                content_data["full_text"] = content_element.get_attribute("innerHTML")
            else:
                # Fallback: get body text
                body = scraper.find_element(By.TAG_NAME, "body")
                content_data["content"] = body.text
                content_data["full_text"] = scraper.get_page_source()
                
        except Exception as e:
            print(f"Warning: Could not extract specific content: {e}")
            # Fallback: get full page source
            content_data["full_text"] = scraper.get_page_source()
            body = scraper.find_element(By.TAG_NAME, "body")
            content_data["content"] = body.text
        
        # Save scraped data
        output_file = "pkulaw_scraped_data.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(content_data, f, indent=2, ensure_ascii=False)
        
        # Also save HTML source
        html_file = "pkulaw_page_source.html"
        with open(html_file, "w", encoding="utf-8") as f:
            f.write(scraper.get_page_source())
        
        print(f"\n✓ Scraping completed!")
        print(f"  - Title: {content_data['title']}")
        print(f"  - Content length: {len(content_data.get('content', '') or '')} characters")
        print(f"  - Data saved to: {output_file}")
        print(f"  - HTML saved to: {html_file}")
        print(f"  - Screenshot saved to: pkulaw_page.png")
        
        # Print first 500 characters of content as preview
        if content_data.get("content"):
            preview = content_data["content"][:500]
            print(f"\nContent preview:\n{preview}...")
        
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()
    finally:
        input("\nPress Enter to close the browser...")
        scraper.close()


if __name__ == "__main__":
    print("Selenium Web Scraper")
    print("=" * 50)
    
    # Scrape pkulaw.com with logged-in profile
    # Using remote debugging method (more reliable than direct profile access)
    pkulaw_url = "https://www.pkulaw.com/lar/1769b31f90a947e89bd71d338eb2698dbdfb.html"
    
    # Check if Chrome is already running with remote debugging
    import urllib.request
    try:
        urllib.request.urlopen("http://localhost:9222/json", timeout=2)
        print("✓ Found Chrome with remote debugging enabled")
        print("  Connecting to existing Chrome instance...\n")
        scrape_pkulaw(pkulaw_url, use_remote_debugging=True)
    except:
        print("\n⚠️  Chrome with remote debugging not found.")
        print("\nTo use the scraper:")
        print("  1. Run this helper script in a separate terminal:")
        print("     ./start_chrome_for_scraping.sh")
        print("  2. Log in to pkulaw.com in that Chrome window")
        print("  3. Then run this script again")
        print("\nAlternatively, you can try the profile method (not recommended):")
        response = input("Try profile method? (y/n): ")
        if response.lower() == 'y':
            scrape_pkulaw(pkulaw_url, use_remote_debugging=False)
        else:
            print("\nPlease use remote debugging for best results.")
            print("Run: ./start_chrome_for_scraping.sh")
    
    # Uncomment to run other examples
    # print("\n1. Scraping quotes from quotes.toscrape.com")
    # example_scrape_quotes()
    
    # print("\n2. Scraping search results")
    # example_scrape_search_results()

