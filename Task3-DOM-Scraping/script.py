import json
from playwright.sync_api import sync_playwright

URL = "https://egypt.blsspainglobal.com/Global/CaptchaPublic/GenerateCaptcha?data=4CDiA9odF2%2b%2bsWCkAU8htqZkgDyUa5SR6waINtJfg1ThGb6rPIIpxNjefP9UkAaSp%2fGsNNuJJi5Zt1nbVACkDRusgqfb418%2bScFkcoa1F0I%3d"


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        page.goto(URL, wait_until="networkidle")

        page.wait_for_selector("img.captcha-img", state="attached", timeout=10000)

        # 1. Get all images
        all_images = []
        image_locators = page.locator("img.captcha-img").all()
        for img in image_locators:
            src = img.get_attribute("src")
            base64_data = src.split("base64,")[1] if "base64," in src else src
            all_images.append(base64_data)

        with open("allimages.json", "w") as f:
            json.dump(all_images, f, indent=2)

        # 2. Get the 9 truly visible images using elementFromPoint
        visible_images_srcs = page.evaluate("""() => {
            const imgs = Array.from(document.querySelectorAll('img.captcha-img')).filter(i => i.offsetWidth > 0 && i.offsetHeight > 0);
            const centers = new Set();
            imgs.forEach(img => {
                const rect = img.getBoundingClientRect();
                const cx = Math.round(rect.left + rect.width / 2);
                const cy = Math.round(rect.top + rect.height / 2);
                centers.add(`${cx},${cy}`);
            });
            
            const topImages = [];
            for (const center of centers) {
                const [cx, cy] = center.split(',').map(Number);
                const el = document.elementFromPoint(cx, cy);
                if (el && el.tagName.toLowerCase() === 'img') {
                    topImages.push(el.src);
                } else if (el && el.querySelector) {
                    const img = el.querySelector('img.captcha-img');
                    if (img) {
                        topImages.push(img.src);
                    } else if (el.closest && el.closest('div') && el.closest('div').querySelector('img.captcha-img')) {
                        topImages.push(el.closest('div').querySelector('img.captcha-img').src);
                    }
                }
            }
            return topImages;
        }""")

        visible_images = []
        for src in visible_images_srcs:
            base64_data = src.split("base64,")[1] if "base64," in src else src
            visible_images.append(base64_data)

        with open("visible_images_only.json", "w") as f:
            json.dump(visible_images, f, indent=2)
        print(f"Saved {len(visible_images)} visible images.")

        # 3. Get the truly visible instruction using elementFromPoint
        top_instruction = page.evaluate("""() => {
            const instrs = Array.from(document.querySelectorAll('div')).filter(d => d.innerText.includes('Please select all boxes with number') && d.offsetWidth > 0 && d.offsetHeight > 0);
            
            // They are usually stacked on top of each other. Let's find their centers.
            const textNodes = instrs.filter(d => d.children.length === 0 || Array.from(d.childNodes).every(c => c.nodeType === 3 || c.tagName === 'BR'));
            if (textNodes.length === 0) return "No instruction found";
            
            const rect = textNodes[0].getBoundingClientRect();
            const cx = Math.round(rect.left + rect.width / 2);
            const cy = Math.round(rect.top + rect.height / 2);
            
            const el = document.elementFromPoint(cx, cy);
            if (el) {
                const text = el.innerText || el.textContent;
                const match = text.match(/Please select all boxes with number \\d+/);
                if (match) return match[0];
            }
            return null;
        }""")

        print(f"Visible Instruction Found: '{top_instruction}'")

        browser.close()


if __name__ == "__main__":
    run()
