# Network Interception and Turnstile Bypass Script

This document provides a detailed explanation of the `script.py` file located in the `Task2-Network-Interception` directory. 

## Overview

The purpose of this script is to demonstrate how to intercept network requests to prevent Cloudflare Turnstile from loading, extract its configuration details from the DOM, and programmatically inject a previously solved Turnstile token to successfully bypass the verification challenge. This effectively bypasses the frontend execution of the CAPTCHA entirely.

## Prerequisites

- **Playwright (`playwright`):** Used for browser automation and network interception.
- **Python `python-dotenv`:** Used to load environment variables from the `.env` file securely.
- **Valid Token:** The script requires a valid, unused Cloudflare Turnstile token to be present in the `.env` file under the key `CF_TURNSTILE_TOKEN`. Because Turnstile tokens have a short time-to-live (TTL) and are single-use, this token must be freshly generated (e.g., using the script from Task 1).

## Step-by-Step Code Explanation

### 1. Environment Setup

```python
from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv

# Load the .env file containing the CF_TURNSTILE_TOKEN
load_dotenv("/home/abdo/Code/Python/ABM-Tasks/Task2-Network-Interception/.env")

TURNSTILE_TOKEN = os.getenv("CF_TURNSTILE_TOKEN")
```
The script begins by importing necessary libraries and loading the `.env` file to retrieve the injected `CF_TURNSTILE_TOKEN`. It prints a truncated version of the token for verification without exposing the entire string.

### 2. Browser Launch and Network Interception Setup

```python
def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        turnstile_blocked = False

        def handle_route(route):
            nonlocal turnstile_blocked
            url = route.request.url
            if "challenges.cloudflare.com/turnstile/v0/api.js" in url:
                print(f"[Intercept] Blocked Turnstile script from loading: {url}")
                turnstile_blocked = True
                route.abort()
            else:
                route.continue_()

        # Enable interception
        page.route('**/*', handle_route)
```
- A Chromium browser instance is launched.
- We set up a network interception route using `page.route('**/*', handle_route)`. This command tells Playwright to pause every outgoing network request and pass it to the `handle_route` function.
- Inside `handle_route`, we inspect the URL. If the URL matches the Cloudflare Turnstile API endpoint (`challenges.cloudflare.com/turnstile/v0/api.js`), we call `route.abort()`. This completely blocks the script from loading, meaning the Turnstile widget will never render or execute its internal logic. All other requests are allowed through with `route.continue()`.

### 3. Navigation and Interception Verification

```python
        page.goto('https://cd.captchaaiplus.com/turnstile.html')
        page.wait_for_load_state("networkidle")

        print("\n--- Verification: Did Turnstile Load? ---")
        if turnstile_blocked:
            print("Verified: The request to Turnstile API script was successfully intercepted and blocked.")
        
        # Verify no Turnstile frames were loaded
        turnstile_frames = [f for f in page.frames if "challenges.cloudflare.com" in f.url]
        if not turnstile_frames:
            print("Verified: No Turnstile iframes exist on the page.")
```
The script navigates to the target page. After the page settles, it runs two checks:
1. It checks the `turnstile_blocked` boolean to ensure the network request was actually caught and aborted.
2. It inspects all frames currently loaded on the page (`page.frames`). Since the initial API script was blocked, Turnstile cannot inject its iframe challenge into the DOM.

### 4. Capturing Turnstile Configuration Details

```python
        cf_div = page.locator('.cf-turnstile')
        if cf_div.count() > 0:
            sitekey = cf_div.get_attribute('data-sitekey')
            action = cf_div.get_attribute('data-action')
            cdata = cf_div.get_attribute('data-cdata')
            pagedata = cf_div.get_attribute('data-pagedata')
```
Even though the script is blocked, the target website still contains the HTML scaffolding designed to host the widget. By querying the DOM for the `.cf-turnstile` element, we can extract the configuration data the site owner intended to pass to Turnstile. The only guaranteed attribute is `data-sitekey`. The others (`data-action`, `data-cdata`, `data-pagedata`) are optional and will return `None` if they aren't explicitly set in the site's HTML.

### 5. Token Injection and Form Submission

```python
        if TURNSTILE_TOKEN:
            # We inject the hidden input that the original Turnstile script would have generated
            page.evaluate(f'''() => {{
                const form = document.getElementById("turnstile-form");
                const input = document.createElement("input");
                input.type = "hidden";
                input.name = "cf-turnstile-response";
                input.value = "{TURNSTILE_TOKEN}";
                form.appendChild(input);
            }}''')
            print("Successfully injected the hidden cf-turnstile-response input.")
            
            print("Clicking Submit...")
            page.locator('input[type="submit"]').click()
```
Because the Turnstile API never loaded, the hidden `<input name="cf-turnstile-response">` element that normally holds the verification token is missing from the form.
Using `page.evaluate()`, we execute JavaScript directly in the browser's context to:
1. Locate the target form.
2. Dynamically create a hidden input field.
3. Assign it the name expected by the server (`cf-turnstile-response`).
4. Set its value to the pre-solved token loaded from the `.env` file.
5. Append this new input to the form.

Finally, the script clicks the "Submit" button to send the payload to the server.

### 6. Result Verification

```python
            page.locator('#result').wait_for(state="visible", timeout=10000)
            result_text = page.locator('#result').inner_text()
            print("\n--- Final Result ---")
            print(f"Message from server: {result_text}")
```
The script waits for the `#result` element to appear (which happens after the server responds to the form submission) and prints the outcome. If a valid, unused token was injected, the server will respond with a success message (e.g., "Success! Verified"), proving the frontend block and manual injection were successful.
