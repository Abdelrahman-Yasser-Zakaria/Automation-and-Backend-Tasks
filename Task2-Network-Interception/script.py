from playwright.sync_api import sync_playwright
import os
from dotenv import load_dotenv

# Load the .env file containing the CF_TURNSTILE_TOKEN
load_dotenv("/home/abdo/Code/Python/ABM-Tasks/Task2-Network-Interception/.env")

TURNSTILE_TOKEN = os.getenv("CF_TURNSTILE_TOKEN")

def run():
    print(f"Loaded Token: {TURNSTILE_TOKEN[:30]}... (truncated for security)")
    with sync_playwright() as p:
        # Launch browser
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        # Variable to keep track of intercepted turnstile request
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

        print("[Action] Navigating to https://cd.captchaaiplus.com/turnstile.html")
        page.goto('https://cd.captchaaiplus.com/turnstile.html')
        page.wait_for_load_state("networkidle")

        print("\n--- Verification: Did Turnstile Load? ---")
        if turnstile_blocked:
            print("Verified: The request to Turnstile API script was successfully intercepted and blocked.")
        
        # Verify no Turnstile frames were loaded
        turnstile_frames = [f for f in page.frames if "challenges.cloudflare.com" in f.url]
        if not turnstile_frames:
            print("Verified: No Turnstile iframes exist on the page.")
        else:
            print(f"Warning: Found {len(turnstile_frames)} Turnstile iframe(s).")
            
        print("\n--- Capturing Turnstile Details ---")
        # Extract sitekey, action, cdata, pagedata from the .cf-turnstile div
        cf_div = page.locator('.cf-turnstile')
        if cf_div.count() > 0:
            sitekey = cf_div.get_attribute('data-sitekey')
            action = cf_div.get_attribute('data-action')
            cdata = cf_div.get_attribute('data-cdata')
            pagedata = cf_div.get_attribute('data-pagedata')
            
            print(f"Sitekey: {sitekey}")
            print(f"Pageaction (data-action): {action}")
            print(f"cdata (data-cdata): {cdata}")
            print(f"pagedata (data-pagedata): {pagedata}")
        else:
            print("Could not find .cf-turnstile element on the page!")
            
        print("\n--- Injecting Token and Submitting ---")
        # Inject the token into the form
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
            
            # Wait for result
            page.locator('#result').wait_for(state="visible", timeout=10000)
            result_text = page.locator('#result').inner_text()
            print("\n--- Final Result ---")
            print(f"Message from server: {result_text}")
        else:
            print("Error: No valid CF_TURNSTILE_TOKEN found in .env file.")

        browser.close()

if __name__ == "__main__":
    run()
