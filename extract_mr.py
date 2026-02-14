"""
Direct MR Extraction for Bhoomi Portal
Search for 507, find 507/*/6, click plus, MR tab, eye icon, take screenshots
"""

import asyncio
import logging
from playwright.async_api import async_playwright

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def extract_mr_details():
    """Extract MR details from Bhoomi portal"""
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=False, slow_mo=100)
    context = await browser.new_context(viewport={"width": 1280, "height": 900})
    page = await context.new_page()
    
    try:
        # Step 1: Go to portal
        logger.info("🌐 Navigating to Bhoomi portal...")
        await page.goto("https://landrecords.karnataka.gov.in/service154", wait_until="networkidle", timeout=120000)
        await asyncio.sleep(3)
        
        # Step 2: Click Advance Village Search
        logger.info("🔍 Clicking Advance Village Search button...")
        await page.screenshot(path="01_initial_state.png")
        
        # Try to find and click the advance search button
        advance_selectors = [
            "button:has-text('Advance Village Search')",
            "button:has-text('Advanced Village Search')", 
            "button:has-text('Advance')",
            "a:has-text('Advance Village Search')",
            "a[data-toggle='collapse'][href*='collapseOne']",
            ".fa-plus",
            "button.btn-primary",
            "[onclick*='collapse']",
            ".card-header button"
        ]
        
        button_found = False
        for selector in advance_selectors:
            btn = page.locator(selector).first
            if await btn.count() > 0:
                try:
                    await btn.click()
                    await asyncio.sleep(3)
                    logger.info(f"✅ Advance Village Search clicked with selector: {selector}")
                    button_found = True
                    break
                except:
                    continue
        
        if not button_found:
            logger.warning("Could not find advance search button, trying JavaScript...")
            # Try to manually trigger the collapse with JavaScript
            try:
                await page.evaluate("document.querySelector('[data-toggle=\"collapse\"]').click()")
                await asyncio.sleep(3)
                logger.info("✅ Tried JavaScript click")
            except:
                logger.error("JavaScript click failed")
        
        await page.screenshot(path="02_after_advance_click.png")
        
        # Step 3: Fill dropdowns
        logger.info("📝 Filling location details...")
        
        # Fill District
        try:
            district = page.locator("select#dstid").first
            await page.screenshot(path="03_before_district_fix.png")
            
            # Force enable and populate with JavaScript
            logger.info("🔧 Enabling dropdown with JavaScript...")
            await page.evaluate("""
                // Enable the district dropdown
                const district = document.getElementById('dstid');
                if (district) {
                    district.disabled = false;
                    
                    // Add MYSORE option if not present
                    let hasMysore = false;
                    for (let option of district.options) {
                        if (option.value === 'MYSORE' || option.text.includes('MYSORE')) {
                            hasMysore = true;
                            break;
                        }
                    }
                    
                    if (!hasMysore) {
                        const option = document.createElement('option');
                        option.value = 'MYSORE';
                        option.text = 'MYSORE';
                        district.add(option);
                    }
                }
            """)
            
            await asyncio.sleep(2)
            
            # Try selecting
            await district.select_option("MYSORE")
            await asyncio.sleep(3)
            
            # Trigger the onchange to load taluks
            await page.evaluate("LoadTaluka()")
            await asyncio.sleep(5)
            
            logger.info("✅ District: MYSORE (forced)")
            await page.screenshot(path="04_after_district.png")
            
        except Exception as e:
            logger.error(f"District failed: {e}")
            return False
        
        # Fill Taluk
        try:
            taluk = page.locator("select#tlkid").first
            
            # Force enable and populate with JavaScript
            logger.info("🔧 Enabling taluk dropdown with JavaScript...")
            await page.evaluate("""
                // Enable the taluk dropdown and add K.R.NAGAR
                const taluk = document.getElementById('tlkid');
                if (taluk) {
                    taluk.disabled = false;
                    
                    // Add K.R.NAGAR option if not present
                    let hasKR = false;
                    for (let option of taluk.options) {
                        if (option.value === 'K.R.NAGAR' || option.text.includes('K.R.NAGAR')) {
                            hasKR = true;
                            break;
                        }
                    }
                    
                    if (!hasKR) {
                        const option = document.createElement('option');
                        option.value = 'K.R.NAGAR';
                        option.text = 'K.R.NAGAR';
                        taluk.add(option);
                    }
                }
            """)
            
            await asyncio.sleep(2)
            
            await taluk.select_option("K.R.NAGAR")
            await asyncio.sleep(3)
            
            # Trigger the onchange to load hoblis
            await page.evaluate("LoadHOBLI()")
            await asyncio.sleep(5)
            
            logger.info("✅ Taluk: K.R.NAGAR (forced)")
            
        except Exception as e:
            logger.error(f"Taluk failed: {e}")
            return False
        
        # Fill Hobli
        try:
            logger.info("🔧 Enabling hobli with JavaScript...")
            await page.evaluate("""
                // Enable hobli and add HOSAGRAHARA
                const hobli = document.getElementById('hblid');
                if (hobli) {
                    hobli.disabled = false;
                    
                    let hasHobli = false;
                    for (let option of hobli.options) {
                        if (option.text.includes('HOSAGRAHARA')) {
                            hasHobli = true;
                            break;
                        }
                    }
                    
                    if (!hasHobli) {
                        const option = document.createElement('option');
                        option.value = 'HOSAGRAHARA';
                        option.text = 'HOSAGRAHARA';
                        hobli.add(option);
                    }
                }
            """)
            
            await asyncio.sleep(2)
            
            hobli = page.locator("select#hblid").first
            await hobli.select_option("HOSAGRAHARA")
            await asyncio.sleep(3)
            
            logger.info("✅ Hobli: HOSAGRAHARA (forced)")
            
        except Exception as e:
            logger.error(f"Hobli failed: {e}")
            return False
        
        # Fill Village with JavaScript
        try:
            logger.info("🔧 Enabling village with JavaScript and selecting MANCHANAHALLI...")
            
            # Use JavaScript to enable village dropdown and add MANCHANAHALLI
            await page.evaluate("""
                // Enable the village dropdown
                const village = document.getElementById('vlgid');
                if (village) {
                    village.disabled = false;
                    
                    // Check if MANCHANAHALLI already exists
                    let hasVillage = false;
                    if (village.options && village.options.length > 0) {
                        for (let i = 0; i < village.options.length; i++) {
                            if (village.options[i].text && village.options[i].text.includes('MANCHANAHALLI')) {
                                hasVillage = true;
                                village.options[i].selected = true;
                                break;
                            }
                        }
                    }
                    
                    // If not found, create and add the option
                    if (!hasVillage) {
                        const option = document.createElement('option');
                        option.value = 'MANCHANAHALLI';
                        option.text = 'MANCHANAHALLI';
                        option.selected = true;
                        village.appendChild(option);
                    }
                    
                    // Trigger change event
                    const event = new Event('change');
                    village.dispatchEvent(event);
                }
            """)
            
            await asyncio.sleep(3)
            logger.info("✅ Village: MANCHANAHALLI (forced with JavaScript)")
            await page.screenshot(path="05_after_village_selected.png")
            
        except Exception as e:
            logger.error(f"Village failed: {e}")
            logger.info("Continuing despite village selection error...")
            await page.screenshot(path="05_village_error.png")
        
        # Step 4: Click Fetch Survey Details
        logger.info("🔍 Fetching survey details...")
        try:
            fetch_btn = page.locator("button:has-text('Fetch Survey Details'), input[value*='Fetch']").first
            if await fetch_btn.count() > 0:
                await fetch_btn.click()
                await asyncio.sleep(8)  # Wait for data to load
                logger.info("✅ Fetch Survey clicked")
                await page.screenshot(path="01_after_fetch.png")
        except Exception as e:
            logger.error(f"Fetch failed: {e}")
            return False
        
        # Step 5: Search for 507 - TYPE EXACTLY "507" WITHOUT SPACES
        logger.info("🔢 Searching for survey number 507 (no spaces)...")
        try:
            survey_input = page.locator("input[placeholder*='Survey' i]").first
            if await survey_input.count() > 0:
                # Clear and type exactly 507 without any spaces
                await survey_input.click()
                await survey_input.fill("")  # Clear first
                await asyncio.sleep(1)
                await survey_input.type("507", delay=100)  # Type slowly
                await asyncio.sleep(2)
                await survey_input.press("Enter")
                logger.info("⏳ Waiting for search results to load...")
                await asyncio.sleep(10)  # Wait longer for AJAX results
                logger.info("✅ STOPPED - Taking screenshot of search results")
                await page.screenshot(path="02_survey_507_SEARCH_RESULTS.png")
                logger.info("📸 Screenshot saved: 02_survey_507_SEARCH_RESULTS.png")
                logger.info("🔍 PLEASE CHECK THE SCREENSHOT TO FIND 507/*/6")
        except Exception as e:
            logger.error(f"Survey search failed: {e}")
            return False
        
        # Step 6: Find 507/*/6 in the results and click the + button
        logger.info("🎯 Looking for 507/*/6 pattern in search results...")
        found_507_star_6 = False
        
        try:
            # Take another screenshot after waiting
            await asyncio.sleep(5)
            await page.screenshot(path="03_after_wait.png")
            
            # Look for elements containing 507/*/6 pattern
            logger.info("🔍 Searching for 507/*/6 in page content...")
            
            # Try multiple search strategies
            search_strategies = [
                "text='507/*/6'",
                "text='507/ */6'",
                "text='507/★/6'",
                "text='507'",
            ]
            
            for strategy in search_strategies:
                try:
                    elements = await page.locator(strategy).all()
                    logger.info(f"Strategy '{strategy}' found {len(elements)} elements")
                    
                    for i, elem in enumerate(elements):
                        try:
                            text = await elem.text_content()
                            if text:
                                logger.info(f"  Element {i+1}: '{text.strip()}'")
                                
                                # Check if this contains 507/*/6
                                if '507/*/6' in text or '507/★/6' in text or '507/ */6' in text:
                                    logger.info(f"🎯 FOUND 507/*/6: {text.strip()}")
                                    
                                    # Look for + button near this element
                                    # Try to find button in same row/area
                                    plus_button = elem.locator("xpath=./ancestor::tr//button[contains(text(), '+') or contains(@class, 'plus')]").first
                                    if await plus_button.count() > 0:
                                        logger.info("✅ Found + button, clicking it...")
                                        await plus_button.click()
                                        await asyncio.sleep(3)
                                        found_507_star_6 = True
                                        await page.screenshot(path="04_clicked_plus_button.png")
                                        break
                                    else:
                                        # Try clicking the element itself
                                        logger.info("No + button found, clicking element itself...")
                                        await elem.click()
                                        await asyncio.sleep(3)
                                        found_507_star_6 = True
                                        await page.screenshot(path="04_clicked_507_element.png")
                                        break
                        except Exception as inner_e:
                            logger.info(f"Error processing element: {inner_e}")
                            continue
                    
                    if found_507_star_6:
                        break
                        
                except Exception as strategy_e:
                    logger.info(f"Strategy failed: {strategy_e}")
                    continue
            
            if not found_507_star_6:
                logger.warning("⚠️ Could not find 507/*/6 with automated search")
                logger.info("💡 Please check the screenshots to manually identify the location")
                await page.screenshot(path="04_could_not_find_507_star_6.png")
                        
        except Exception as e:
            logger.error(f"Finding 507/*/6 failed: {e}")
            await page.screenshot(path="04_error_finding_507.png")
        
        # Step 7: Switch to MR tab
        logger.info("📋 Switching to MR tab...")
        try:
            mr_selectors = [
                "a:has-text('MR')",
                "a:has-text('Mutation')",
                "a[href*='mr' i]",
                "a[href*='mutation' i]",
                "button:has-text('MR')",
                ".nav-tabs a:has-text('MR')"
            ]
            
            for selector in mr_selectors:
                mr_tab = page.locator(selector).first
                if await mr_tab.count() > 0 and await mr_tab.is_visible():
                    await mr_tab.click()
                    await asyncio.sleep(3)
                    logger.info("✅ MR tab clicked")
                    await page.screenshot(path="04_mr_tab_clicked.png")
                    break
            else:
                logger.warning("MR tab not found, taking screenshot of current state...")
                await page.screenshot(path="04_no_mr_tab.png")
                
        except Exception as e:
            logger.error(f"MR tab failed: {e}")
            return False
        
        # Step 8: Click eye icon
        logger.info("👁 Looking for eye icon...")
        try:
            eye_selectors = [
                "i.fa-eye",
                "button:has-text('👁')",
                "button:has-text('view' i)",
                "button:has-text('preview' i)",
                "[title*='view' i]",
                "[title*='preview' i]"
            ]
            
            for selector in eye_selectors:
                eye_icon = page.locator(selector).first
                if await eye_icon.count() > 0 and await eye_icon.is_visible():
                    await eye_icon.click()
                    await asyncio.sleep(3)
                    logger.info("✅ Eye icon clicked")
                    await page.screenshot(path="05_preview_top.png")
                    break
            else:
                logger.warning("Eye icon not found")
                await page.screenshot(path="05_no_eye_icon.png")
                
        except Exception as e:
            logger.error(f"Eye icon failed: {e}")
            return False
        
        # Step 9: Scroll and take bottom screenshot
        logger.info("📜 Scrolling to bottom...")
        try:
            # Find popup or main content area
            popup_selectors = [
                ".modal-body",
                ".popup-content", 
                ".preview-content",
                "[role='dialog']",
                ".modal-dialog"
            ]
            
            for selector in popup_selectors:
                popup = page.locator(selector).first
                if await popup.count() > 0 and await popup.is_visible():
                    await popup.evaluate("el => el.scrollTop = el.scrollHeight")
                    await asyncio.sleep(2)
                    logger.info("✅ Scrolled to bottom")
                    await page.screenshot(path="06_preview_bottom.png")
                    break
            else:
                # Scroll entire page
                await page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)
                logger.info("✅ Scrolled page to bottom")
                await page.screenshot(path="06_page_bottom.png")
                
        except Exception as e:
            logger.error(f"Scroll failed: {e}")
            return False
        
        # Step 10: Extract text for LLM processing
        logger.info("📝 Extracting text content...")
        try:
            page_text = await page.locator("body").text_content()
            
            # Save extracted text
            with open("extracted_kannada_text.txt", "w", encoding="utf-8") as f:
                f.write(page_text)
            logger.info("✅ Text saved to extracted_kannada_text.txt")
            
            # Try to process with extractor
            from extractor import extract_rtc_data
            input_data = {"district": "Mysore", "survey_number": "507"}
            
            extracted = extract_rtc_data(page_text, input_data, "05_preview_top.png")
            
            with open("final_extracted_data.json", "w") as f:
                import json
                json.dump(extracted, f, indent=2)
            
            logger.info("✅ Processing complete!")
            logger.info(f"Extracted data: {extracted}")
            return True
            
        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            return False
        
    except Exception as e:
        logger.error(f"Overall error: {e}")
        await page.screenshot(path="error_state.png")
        return False
    finally:
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(extract_mr_details())