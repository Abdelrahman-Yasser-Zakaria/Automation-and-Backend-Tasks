import time
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth, ALL_EVASIONS_DISABLED_KWARGS


def solve_turnstile(headless):
    print(f"\n--- Running with headless={headless} ---")

    # Cloudflare Turnstile detects full playwright-stealth evasions.
    # We only disable navigator_webdriver and mock chrome app/runtime.
    stealth_config = {
        **ALL_EVASIONS_DISABLED_KWARGS,
        "navigator_webdriver": True,
        "chrome_app": True,
        "chrome_runtime": True,
        "navigator_user_agent": True,
        "navigator_languages_override": None,
        "navigator_platform_override": None,
    }

    success = False
    with Stealth(**stealth_config).use_sync(sync_playwright()) as p:
        # Determine launch arguments based on headless mode
        # We always launch with headless=False, but use '--headless=new' to run silently
        # if the user requested headless execution.
        launch_args = [
            "--disable-blink-features=AutomationControlled",
        ]

        if headless:
            launch_args.append("--headless=new")

        browser = p.chromium.launch(
            headless=False,  # Must be False for Turnstile to pass; we use --headless=new instead
            args=launch_args,
            ignore_default_args=["--enable-automation"],
        )

        context = browser.new_context(viewport={"width": 1280, "height": 720})

        page = context.new_page()

        page.goto("https://cd.captchaaiplus.com/turnstile.html")

        print("Waiting for Turnstile verification to complete...")

        def wait_for_token(timeout_ms):
            try:
                page.wait_for_function(
                    "() => { const el = document.querySelector('[name=\"cf-turnstile-response\"]'); return el && el.value !== ''; }",
                    timeout=timeout_ms,
                )
                return True
            except Exception:
                return False

        if wait_for_token(8000):
            token = page.locator('[name="cf-turnstile-response"]').input_value()
            print("Successfully verified automatically!")
            success = True
        else:
            print(
                "Automatic verification failed or required click. Attempting to click..."
            )
            # Find Turnstile iframe and click
            cf_frame = None
            for frame in page.frames:
                if "challenges.cloudflare.com" in frame.url:
                    cf_frame = frame
                    break

            if cf_frame:
                try:
                    print("Found Turnstile frame, attempting to click like a human...")
                    box = cf_frame.locator("body").bounding_box()

                    if box:
                        # Target the center of the iframe
                        target_x = box["x"] + box["width"] / 2
                        target_y = box["y"] + box["height"] / 2

                        # Move mouse to the center in steps
                        page.mouse.move(target_x, target_y, steps=10)
                        time.sleep(0.5)

                        # Click with a slight delay
                        page.mouse.click(target_x, target_y, delay=150)
                        print("Clicked!")
                    else:
                        print(
                            "Could not find bounding box, fallback to standard click."
                        )
                        cf_frame.locator("body").click(delay=150)

                    if wait_for_token(15000):
                        token = page.locator(
                            '[name="cf-turnstile-response"]'
                        ).input_value()
                        print("Successfully verified after click!")
                        print("Full turnstile token:", token)
                        success = True
                    else:
                        print(
                            "Failed to verify after click. Captcha might require manual resolution."
                        )
                except Exception as e:
                    print("Error during click:", e)
            else:
                print("Could not find Turnstile frame.")

        if success:
            # Click submit
            try:
                page.locator("input[type='submit']").click()
                page.locator("#result").wait_for(state="visible", timeout=10000)
                time.sleep(1)

                token = page.locator('[name="cf-turnstile-response"]').input_value()
                print("Full turnstile token:", token)

                result_text = page.locator("#result").inner_text()
                print("Final message:", result_text)

                if "Success" not in result_text:
                    success = False
            except Exception as e:
                print("Error clicking submit or getting result:", e)
                success = False

        browser.close()
    return success


if __name__ == "__main__":

    def turnstile_process():
        total_attempts = 10
        successful_attempts = 0

        print(
            f"Starting {total_attempts} attempts of Turnstile bypass in headed mode..."
        )

        for i in range(1, total_attempts + 1):
            print(f"\n{'=' * 40}")
            print(f"Attempt {i}/{total_attempts}")
            print(f"{'=' * 40}")

            headless_true_result = solve_turnstile(headless=True)
            headless_false_result = solve_turnstile(headless=False)

            is_success = headless_false_result and headless_true_result

            if is_success:
                successful_attempts += 1
                print(f"-> Attempt {i} was SUCCESSFUL.")
            else:
                print(f"-> Attempt {i} FAILED.")

        success_rate = (successful_attempts / total_attempts) * 100

        print(f"\n{'*' * 40}")
        print("FINAL RESULTS:")
        print(f"Total Attempts: {total_attempts}")
        print(f"Successful: {successful_attempts}")
        print(f"Failed: {total_attempts - successful_attempts}")
        print(f"Success Rate: {success_rate}%")
        print(f"{'*' * 40}")

    turnstile_process()
