# Script Explanation: DOM Scraping with Playwright

This document explains the logic and techniques used in `script.py` to extract specific DOM elements from a complex webpage layout.

## Overview
The goal of this script is to scrape captcha images and text instructions from a target webpage. The challenge with this particular page is that it uses a sophisticated DOM obfuscation technique: it stacks multiple hidden or overlaid elements on top of each other. 

Simply querying for all images (`img.captcha-img`) or text returns 100+ elements, many of which are obscured by other elements and not visible to a human user. Traditional visibility checks (like Playwright's `.is_visible()`) are often insufficient here because elements may still be technically "visible" in the DOM layout (e.g. `offsetWidth > 0`) but are visually covered by other elements via `z-index` and absolute positioning.

To overcome this, the script injects JavaScript to simulate the human eye using `document.elementFromPoint(x, y)`.

## Step-by-Step Breakdown

### 1. Initialization and Setup
```python
from playwright.sync_api import sync_playwright
# ...
browser = p.chromium.launch(headless=False)
page = browser.new_page()
page.goto(URL, wait_until="networkidle")
```
The script uses the **Playwright** library to launch a Chromium browser and navigate to the target URL. It waits until the network traffic becomes idle (`networkidle`), ensuring that all dynamic contents and images have been downloaded. It also explicitly waits for the captcha images to be attached to the DOM.

### 2. Extracting All Images
```python
all_images = []
image_locators = page.locator("img.captcha-img").all()
for img in image_locators:
    src = img.get_attribute("src")
    base64_data = src.split("base64,")[1] if "base64," in src else src
    all_images.append(base64_data)
# Saved to allimages.json
```
The script queries for every single image with the class `captcha-img` on the page. It extracts the `src` attribute (which is a base64 encoded image string), removes the `data:image/gif;base64,` prefix if it exists, and appends the raw base64 data to a list. This captures all 100+ images, both visible and visually hidden.

### 3. Extracting Truly Visible Images
```javascript
const imgs = Array.from(document.querySelectorAll('img.captcha-img')).filter(i => i.offsetWidth > 0 && i.offsetHeight > 0);
const centers = new Set();
imgs.forEach(img => {
    const rect = img.getBoundingClientRect();
    const cx = Math.round(rect.left + rect.width / 2);
    const cy = Math.round(rect.top + rect.height / 2);
    centers.add(`${cx},${cy}`);
});
```
To find only the 9 images that a human can actually see, the script runs a Javascript block within the browser context (`page.evaluate`):
1. **Identify Grid Coordinates**: It iterates over all image elements with dimensions greater than 0. It calculates the center `(x, y)` coordinate for each element's bounding box. Because the images are stacked on top of each other in a 3x3 grid, this results in exactly 9 unique center points.
2. **Raycasting with `elementFromPoint`**: For each of the 9 center coordinates, it uses `document.elementFromPoint(cx, cy)`. This native browser API acts like a raycast from the user's eye into the screen—it returns the exact element sitting at the very top of the stacking context (highest `z-index`) at those coordinates.
3. **Capture `src`**: The top-most element is returned and its `src` is extracted. This guarantees we only get the 9 images visible to the human eye. The results are saved into `visible_images_only.json`.

### 4. Extracting the Visible Instruction
```javascript
const instrs = Array.from(document.querySelectorAll('div')).filter(d => d.innerText.includes('Please select all boxes with number') && d.offsetWidth > 0 && d.offsetHeight > 0);
// ... find center of text container ...
const el = document.elementFromPoint(cx, cy);
```
A similar challenge exists for the text instruction ("Please select all boxes with number..."). There are dozens of duplicate or conflicting instructions layered on top of each other.
- The script searches for `div` elements containing the instruction text.
- It finds the center coordinate of the text cluster.
- It once again uses `document.elementFromPoint(cx, cy)` to determine which text node is physically sitting at the very top layer of the DOM stack.
- It uses a regex match (`/Please select all boxes with number \d+/`) to extract and print the exact instruction phrase shown to the user. 

## Summary
By leveraging `document.elementFromPoint()` directly in the browser via Playwright's `page.evaluate()`, the script successfully bypasses DOM manipulation techniques designed to confuse scrapers, accurately mimicking human perception to extract the exact 9 grid images and the single visible instruction.