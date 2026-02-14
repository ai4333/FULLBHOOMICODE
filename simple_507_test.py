"""
Simple test to search for 507 and find the 507/*/6 entry
"""

import asyncio
import logging
from playwright.async_api import async_playwright

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_507_search():
    """Search for 507 and find 507/*/6 entry"""
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=False, slow_mo=100)
    context = await browser.new_context(viewport={"width": 1280, "height": 900})
    page = await context.new_page()
    
    try:
        # Step 1: Go to Bhoomi portal
        logger.info("Navigating to Bhoomi portal...")
        await page.goto("https://landrecords.karnataka.gov.in/service154", wait_until="networkidle", timeout=120000)
        await asyncio.sleep(2)
        
        # Step 2: Click Advance Village Search
        logger.info("Clicking Advance Village Search button...")
        advance_btn = page.locator("button:has-text('Advance Village Search'), button:has-text('Advanced Village Search'), a[data-toggle='collapse'][href*='collapseOne'], .fa-plus, button.btn-primary").first
        if await advance_btn.count() > 0:
            await advance_btn.click()
            await asyncio.sleep(3)
            logger.info("✓ Clicked Advance Village Search")
        
        # Step 3: Fill dropdowns
        logger.info("Filling dropdowns...")
        
        # District - try a different approach
        await asyncio.sleep(10)  # Wait much longer for page to fully load
        logger.info("Taking screenshot to see page state...")
        await page.screenshot(path="page_state.png")
        
        # Try clicking something to trigger load
        await page.click("body")
        await asyncio.sleep(2)
        
        district_select = page.locator("select#dstid").first
        logger.info("Checking district dropdown state...")
        
        # Check if it's still disabled
        is_disabled = await district_select.evaluate("el => el.disabled")
        logger.info(f"District dropdown disabled: {is_disabled}")
        
        # Wait for options to load
        for attempt in range(10):  # Try for 30 seconds
            option_count = await district_select.evaluate("el => el.options.length")
            logger.info(f"Attempt {attempt+1}: District dropdown has {option_count} options")
            if option_count > 1:
                logger.info("Options loaded!")
                break
            await asyncio.sleep(3)
        
        try:
            await district_select.select_option("MYSORE")
            await asyncio.sleep(3)
            logger.info("✓ Selected MYSORE district")
        except Exception as e:
            logger.error(f"Failed to select district: {e}")
            # Try filling with JavaScript
            await page.evaluate("document.getElementById('dstid').value = 'MYSORE'")
            await asyncio.sleep(2)
            await page.evaluate("LoadTaluka()")  # Trigger onchange manually
            await asyncio.sleep(3)
        
        # Taluk
        taluk_select = page.locator("select").nth(1)
        await taluk_select.select_option("K.R.NAGAR")
        await asyncio.sleep(2)
        await taluk_select.press("Enter")  # Since Go button doesn't work
        await asyncio.sleep(3)
        
        # Hobli
        hobli_select = page.locator("select").nth(2)
        await hobli_select.select_option("HOSAGRAHARA")
        await asyncio.sleep(2)
        
        # Village
        village_select = page.locator("select").nth(3)
        await village_select.select_option("MANCHANAHALLI")
        await asyncio.sleep(2)
        
        # Step 4: Click Fetch Survey Details
        logger.info("Clicking Fetch Survey Details...")
        fetch_btn = page.locator("button:has-text('Fetch Survey Details'), input[value*='Fetch']").first
        if await fetch_btn.count() > 0:
            await fetch_btn.click()
            await asyncio.sleep(5)
        
        # Step 5: Search for 507
        logger.info("Searching for survey number: 507")
        survey_input = page.locator("input[placeholder*='Survey' i]").first
        if await survey_input.count() > 0:
            await survey_input.clear()
            await survey_input.fill("507")
            await asyncio.sleep(2)
            await survey_input.press("Enter")
            await asyncio.sleep(5)
            logger.info("✓ Searched for 507")
        
        # Step 6: Take screenshot to see results
        await page.screenshot(path="507_search_results.png")
        logger.info("✓ Screenshot saved as 507_search_results.png")
        
        # Step 7: Look for 507/*/6 pattern
        logger.info("Looking for 507/*/6 pattern...")
        elements_with_507 = await page.locator("*:has-text('507')").all()
        logger.info(f"Found {len(elements_with_507)} elements with '507'")
        
        for i, elem in enumerate(elements_with_507):
            try:
                text = await elem.text_content()
                if text and len(text.strip()) < 100:
                    logger.info(f"Element {i+1}: '{text.strip()}'")
                
                if text and ('507/*/6' in text or '507/★/6' in text):
                    logger.info(f"FOUND 507/*/6: {text.strip()}")
                    # Try to click it
                    await elem.click()
                    await asyncio.sleep(3)
                    await page.screenshot(path="after_clicking_507_star_6.png")
                    logger.info("✓ Clicked 507/*/6 and took screenshot")
                    break
            except:
                continue
        
        # Step 8: Look for MR tab
        logger.info("Looking for MR tab...")
        mr_tab = page.locator("a:has-text('MR'), a:has-text('Mutation')").first
        if await mr_tab.count() > 0:
            await mr_tab.click()
            await asyncio.sleep(3)
            logger.info("✓ Clicked MR tab")
            await page.screenshot(path="after_mr_tab.png")
        
        # Step 9: Look for eye icon
        logger.info("Looking for eye icon...")
        eye_icon = page.locator("i.fa-eye").first
        if await eye_icon.count() > 0:
            await eye_icon.click()
            await asyncio.sleep(3)
            logger.info("✓ Clicked eye icon")
            await page.screenshot(path="preview_top.png")
            
            # Scroll down
            await page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
            await asyncio.sleep(2)
            await page.screenshot(path="preview_bottom.png")
            logger.info("✓ Took bottom screenshot after scrolling")
        
        logger.info("✅ Test completed successfully!")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        await page.screenshot(path="error_screenshot.png")
    finally:
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(test_507_search())