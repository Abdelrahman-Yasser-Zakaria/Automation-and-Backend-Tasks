# Cloudflare Turnstile Bypass with Playwright

This document provides a detailed technical explanation of `script.py`, which is designed to automate the resolution of Cloudflare Turnstile CAPTCHAs using Python and Playwright.

## Overview

Cloudflare Turnstile is an advanced challenge-response system designed to detect automated browser usage. Standard browser automation tools like Playwright are easily detected right out of the box because they leak specific internal signatures (like the Chrome DevTools Protocol flags, `navigator.webdriver` properties, and specific browser dimensions). 

This script successfully navigates and solves Turnstile by utilizing a carefully crafted "minimal stealth" approach combined with precise browser launch arguments.

---

## Technical Implementation Details

### 1. The "Minimal Stealth" Configuration

The most critical part of this script is how it configures the `playwright-stealth` package.

```python
stealth_config = {
    **ALL_EVASIONS_DISABLED_KWARGS,
    "navigator_webdriver": True,
    "chrome_app": True,
    "chrome_runtime": True,
    "navigator_user_agent": True,
    "navigator_languages_override": None,
    "navigator_platform_override": None,
}
```

**Why this matters:**
By default, `playwright-stealth` attempts to spoof *everything*—WebGL vendors, browser plugins, hardware concurrency, and user-agents. However, modern Cloudflare Turnstile detects when a browser is trying *too hard* to hide. If Turnstile notices inconsistencies between spoofed hardware values and actual browser behavior, it immediately throws a "Verification Failed" error.

Instead, the script:
1. Disables all stealth evasions by default (`ALL_EVASIONS_DISABLED_KWARGS`).
2. Enables *only* the most critical evasion: hiding the `navigator.webdriver = true` flag.
3. Mocks the presence of the `chrome.app` and `chrome.runtime` objects, which standard non-automated Chrome browsers possess.
4. Allows dynamic User-Agent manipulation via `"navigator_user_agent": True`.
5. Ensures no overrides are applied to languages or platforms, letting the actual browser environment provide genuine, consistent data to Turnstile.

### 2. Context Manager Stealth Application

```python
with Stealth(**stealth_config).use_sync(sync_playwright()) as p:
```
The script uses the modern `use_sync()` context manager provided by `playwright-stealth`. This ensures that stealth evasions are deeply injected into the Playwright instance *before* contexts or pages are created, providing a more reliable mask than applying stealth directly to a page after it's instantiated.

### 3. Chromium Launch Arguments and Headless Bypass

```python
launch_args = ["--disable-blink-features=AutomationControlled"]
if headless:
    launch_args.append("--headless=new")
    
browser = p.chromium.launch(
    headless=False, # Must be False; we use --headless=new instead
    args=launch_args,
    ignore_default_args=["--enable-automation"]
)

# Strip "Headless" from User-Agent
dummy_page = browser.new_page()
default_ua = dummy_page.evaluate("navigator.userAgent")
dummy_page.close()
real_ua = default_ua.replace("HeadlessChrome", "Chrome")

context = browser.new_context(viewport={"width": 1280, "height": 720}, user_agent=real_ua)
```

**Bypassing Headless Detection:**
Standard Playwright `headless=True` uses the legacy headless architecture. Cloudflare easily detects this legacy mode by checking WebGL vendors (identifying software renderers like SwiftShader) and canvas pixel drawing discrepancies. 

To run silently without being flagged, the script uses a two-step bypass:
1. **"New Headless" Mode:** It launches the browser with `headless=False` (to trigger the real GPU/rendering pipeline) but passes the `--headless=new` argument to hide the window. This provides Cloudflare with genuine hardware fingerprints.
2. **Dynamic User-Agent Correction:** Even in "New Headless" mode, Chromium injects "HeadlessChrome" into the User-Agent string. Turnstile checks if the User-Agent explicitly declares itself as headless. The script dynamically extracts the browser's exact User-Agent, strips out "HeadlessChrome", and replaces it with standard "Chrome" for the new context.
3. **Internal Flags:** `--disable-blink-features=AutomationControlled` hides the automation blink feature, and `ignore_default_args=["--enable-automation"]` strips out standard CDP automation banners.

### 4. Verification Logic & Human-like Interaction

The script attempts a graceful resolution in two stages:

**Stage 1: Automatic Resolution**
It waits up to 8 seconds for the Turnstile widget to solve itself. Because the browser profile looks legitimate and non-automated, Turnstile will frequently pass the challenge automatically without requiring a click. It detects success by checking if the hidden `cf-turnstile-response` input field gets populated with a token.

**Stage 2: Human-like Fallback Click**
If the challenge requires an interactive click ("Verify you are human"), the script handles it safely:
1. It locates the specific iframe sourced from `challenges.cloudflare.com`.
2. Instead of directly calling `.click()` on an element (which fires an instant, unnatural Javascript event), it calculates the center bounding box of the iframe.
3. It uses `page.mouse.move()` broken down into "steps" to simulate a real mouse trajectory.
4. It introduces a slight `delay` during the click to simulate human mouse down/up actions.

### 5. Automated Retry Logic and Testing
To ensure the bypass is robust and highly reliable, the script includes a `turnstile_process()` runner block:
```python
def turnstile_process():
    total_attempts = 10
    # ...
    headless_true_result = solve_turnstile(headless=True)
    headless_false_result = solve_turnstile(headless=False)
```
This loop runs the entire bypass process 10 consecutive times. In each iteration, it runs the test *both* fully headed and using the new headless mode, requiring both to pass for a successful iteration. It tracks failures and outputs a final success rate percentage, confirming the stability of the bypass configuration.

### 6. Token Extraction and Submission

```python
token = page.locator('[name="cf-turnstile-response"]').input_value()
```
Once verification succeeds (either automatically or via click), Turnstile injects a cryptographic token into a hidden input field named `cf-turnstile-response`. The script extracts this exact token. In a real-world scraping or automation scenario, this token is what you would pass along with your POST request to bypass the server-side Cloudflare check. 

Finally, the script clicks the submit button to demonstrate that the server accepts the token, resulting in the final success message.
