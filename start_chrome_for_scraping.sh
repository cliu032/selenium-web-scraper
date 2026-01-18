#!/bin/bash
# Alternative method: Start Chrome with a temporary user data directory
# This works around Chrome's "non-default data directory" requirement

CHROME_APP="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
TEMP_DATA_DIR="$HOME/.chrome-selenium-temp"

# Create temporary directory if it doesn't exist
mkdir -p "$TEMP_DATA_DIR"

echo "Starting Chrome with temporary user data directory..."
echo "Note: This uses a temporary profile. You may need to log in again."
echo ""
echo "Press Ctrl+C to stop Chrome when done."
echo ""

exec "$CHROME_APP" \
    --remote-debugging-port=9222 \
    --user-data-dir="$TEMP_DATA_DIR" \
    --no-first-run \
    --no-default-browser-check

