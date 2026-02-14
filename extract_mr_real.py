import asyncio
import logging
from playwright.async_api import async_playwright

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def extract_mr_properly():
    """Extract MR details using real Chrome with proper AJAX handling"""
    playwright = await async_playwright().start()
    
    # Use real Chrome/Chromium
    browser = await playwright.chromium.launch(
        headless=False,  # Show the browser
        slow_mo=200,     # Slow down actions
        args=['--start-maximized']
    )
    
    context = await browser.new_context(
        viewport={"width": 1400, "height": 900},
        user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    
    page = await context.new_page()
    
    try:
        # Step 1: Go to portal
        logger.info("🌐 Opening Bhoomi portal in real Chrome...")
        await page.goto("https://landrecords.karnataka.gov.in/service154", wait_until="networkidle", timeout=120000)
        await asyncio.sleep(5)  # Wait for initial load
        
        await page.screenshot(path="00_initial_load.png")
        logger.info("✅ Portal loaded")
        
        # Step 2: Click Advance Village Search
        logger.info("🔍 Clicking Advance Village Search...")
        
        # Try multiple selectors
        selectors = [
            "a:has-text('Advance Village Search')",
            "button:has-text('Advance')",
            "[data-toggle='collapse']",
            ".fa-plus",
            "a[href*='collapse']"
        ]
        
        clicked = False
        for selector in selectors:
            try:
                elem = page.locator(selector).first
                if await elem.count() > 0 and await elem.is_visible():
                    await elem.click()
                    await asyncio.sleep(3)
                    logger.info(f"✅ Clicked: {selector}")
                    clicked = True
                    break
            except:
                continue
        
        if not clicked:
            logger.error("❌ Could not click Advance Village Search")
            return
        
        await page.screenshot(path="01_after_advance_click.png")
        
        # Step 3: Wait for and fill District dropdown with REAL options
        logger.info("📝 Selecting District (waiting for real options)...")
        
        district_select = page.locator("select#dstid").first
        
        # Wait for dropdown to be enabled and have options
        for attempt in range(30):  # Wait up to 30 seconds
            is_disabled = await district_select.evaluate("el => el.disabled")
            option_count = await district_select.evaluate("el => el.options.length")
            
            if not is_disabled and option_count > 1:
                logger.info(f"✅ District dropdown ready: {option_count} options")
                break
            
            logger.info(f"Wait {attempt+1}: disabled={is_disabled}, options={option_count}")
            await asyncio.sleep(1)
        
        # Select MYSORE from real options and trigger change
        try:
            # Find MYSORE in the options
            options = await district_select.evaluate("el => Array.from(el.options).map(o => ({value: o.value, text: o.text}))")
            mysore_value = None
            for opt in options:
                if 'MYSORE' in opt['text'].upper():
                    mysore_value = opt['value']
                    logger.info(f"Found MYSORE with value: {mysore_value}")
                    break
            
            if mysore_value:
                # Select using JavaScript to ensure onchange fires
                await page.evaluate(f"""
                    const district = document.getElementById('dstid');
                    district.value = '{mysore_value}';
                    district.dispatchEvent(new Event('change'));
                """)
                logger.info("✅ Selected District: MYSORE (via JavaScript)")
            else:
                logger.error("MYSORE not found in district options!")
                return
                
        except Exception as e:
            logger.error(f"District selection failed: {e}")
            return
        
        await asyncio.sleep(3)
        await page.screenshot(path="02_after_district.png")
        
        # Step 4: Wait for and fill Taluk dropdown
        logger.info("📝 Selecting Taluk (waiting for AJAX)...")
        
        taluk_select = page.locator("select#tlkid").first
        
        # Wait for taluk options to load
        for attempt in range(30):
            is_disabled = await taluk_select.evaluate("el => el.disabled")
            option_count = await taluk_select.evaluate("el => el.options.length")
            
            if not is_disabled and option_count > 1:
                logger.info(f"✅ Taluk dropdown ready: {option_count} options")
                break
            
            logger.info(f"Taluk wait {attempt+1}: disabled={is_disabled}, options={option_count}")
            await asyncio.sleep(1)
        
        # Show available options
        options = await taluk_select.evaluate("el => Array.from(el.options).map(o => ({value: o.value, text: o.text}))")
        logger.info(f"Available taluks: {options}")
        
        # Select K.R.Nagar using JavaScript
        try:
            # Find K.R.Nagar in the options
            kr_nagar_value = None
            for opt in options:
                if 'K.R' in opt['text'].upper() or 'K R' in opt['text'].upper() or 'KR' in opt['text'].upper():
                    kr_nagar_value = opt['value']
                    logger.info(f"Found K.R.Nagar with value: {kr_nagar_value}")
                    break
            
            if kr_nagar_value:
                await page.evaluate(f"""
                    const taluk = document.getElementById('tlkid');
                    taluk.value = '{kr_nagar_value}';
                    taluk.dispatchEvent(new Event('change'));
                """)
                logger.info("✅ Selected Taluk: K.R.NAGAR (via JavaScript)")
            else:
                logger.error("K.R.Nagar not found!")
                return
                
        except Exception as e:
            logger.error(f"Taluk selection failed: {e}")
            return
        
        await asyncio.sleep(3)
        await page.screenshot(path="03_after_taluk.png")
        
        # Step 5: Wait for and fill Hobli dropdown
        logger.info("📝 Selecting Hobli...")
        
        hobli_select = page.locator("select#hblid").first
        
        for attempt in range(30):
            is_disabled = await hobli_select.evaluate("el => el.disabled")
            option_count = await hobli_select.evaluate("el => el.options.length")
            
            if not is_disabled and option_count > 1:
                logger.info(f"✅ Hobli dropdown ready: {option_count} options")
                break
            
            logger.info(f"Hobli wait {attempt+1}: disabled={is_disabled}, options={option_count}")
            await asyncio.sleep(1)
        
        # Show options
        options = await hobli_select.evaluate("el => Array.from(el.options).map(o => ({value: o.value, text: o.text}))")
        logger.info(f"Available hoblis: {options}")
        
        try:
            # Find HOSAGRAHARA in options
            hobli_value = None
            for opt in options:
                if 'HOSAGRAHARA' in opt['text'].upper():
                    hobli_value = opt['value']
                    logger.info(f"Found HOSAGRAHARA with value: {hobli_value}")
                    break
            
            if hobli_value:
                await page.evaluate(f"""
                    const hobli = document.getElementById('hblid');
                    hobli.value = '{hobli_value}';
                    hobli.dispatchEvent(new Event('change'));
                """)
                logger.info("✅ Selected Hobli: HOSAGRAHARA (via JavaScript)")
            else:
                logger.error("HOSAGRAHARA not found!")
                return
                
        except Exception as e:
            logger.error(f"Hobli selection failed: {e}")
            return
        
        await asyncio.sleep(3)
        await page.screenshot(path="04_after_hobli.png")
        
        # Step 6: Wait for and fill Village dropdown (THIS IS THE KEY!)
        logger.info("📝 Selecting Village MANCHANAHALLI (CRITICAL STEP)...")
        
        # Try different selectors for village
        village_selectors = ["select#vlgid", "select[name='village']", "select#village", "select"]
        village_select = None
        
        for selector in village_selectors:
            try:
                elem = page.locator(selector).first
                if await elem.count() > 0:
                    village_select = elem
                    logger.info(f"Found village dropdown with selector: {selector}")
                    break
            except:
                continue
        
        if not village_select:
            logger.error("❌ Could not find village dropdown!")
            await page.screenshot(path="04b_no_village_dropdown.png")
            return
        
        for attempt in range(30):
            try:
                is_disabled = await village_select.evaluate("el => el.disabled")
                option_count = await village_select.evaluate("el => el.options.length")
                
                if not is_disabled and option_count > 1:
                    logger.info(f"✅ Village dropdown ready: {option_count} options")
                    break
                
                logger.info(f"Village wait {attempt+1}: disabled={is_disabled}, options={option_count}")
            except Exception as e:
                logger.info(f"Village wait {attempt+1}: Error - {e}")
            await asyncio.sleep(1)
        
        # Show ALL village options
        options = await village_select.evaluate("el => Array.from(el.options).map(o => ({value: o.value, text: o.text}))")
        logger.info(f"Available villages ({len(options)} total):")
        for i, opt in enumerate(options[:20]):  # Show first 20
            logger.info(f"  {i+1}. {opt['text']} (value: {opt['value']})")
        
        # Find and select MANCHANAHALLI using JavaScript
        try:
            village_value = None
            for opt in options:
                if 'MANCHANAHALLI' in opt['text'].upper():
                    village_value = opt['value']
                    logger.info(f"Found MANCHANAHALLI with value: {village_value}")
                    break
            
            if village_value:
                await page.evaluate(f"""
                    const village = document.getElementById('vlgid');
                    village.value = '{village_value}';
                    village.dispatchEvent(new Event('change'));
                """)
                logger.info("✅ SELECTED VILLAGE: MANCHANAHALLI (via JavaScript)")
            else:
                logger.error("❌ MANCHANAHALLI not found in dropdown options!")
                await page.screenshot(path="04b_village_not_found.png")
                return
                
        except Exception as e:
            logger.error(f"Village selection failed: {e}")
            return
        
        await asyncio.sleep(3)
        await page.screenshot(path="05_after_village.png")
        logger.info("✅ All location details filled successfully!")
        
        # Step 7: Click Fetch Survey Details
        logger.info("🔍 Clicking Fetch Survey Details...")
        
        fetch_btn = page.locator("button:has-text('Fetch Survey Details')").first
        if await fetch_btn.count() > 0:
            await fetch_btn.click()
            logger.info("✅ Fetch Survey Details clicked")
        else:
            # Try by input
            fetch_input = page.locator("input[value*='Fetch']").first
            if await fetch_input.count() > 0:
                await fetch_input.click()
                logger.info("✅ Fetch Survey Details clicked (input)")
        
        await asyncio.sleep(10)  # Wait for results to load
        await page.screenshot(path="06_after_fetch.png")
        
        # Step 8: Search for 507
        logger.info("🔢 Searching for survey number 507...")
        
        survey_input = page.locator("input[placeholder*='Survey' i]").first
        if await survey_input.count() > 0:
            await survey_input.fill("")
            await asyncio.sleep(1)
            await survey_input.type("507")
            await asyncio.sleep(2)
            await survey_input.press("Enter")
            logger.info("✅ Typed 507 and pressed Enter")
        
        await asyncio.sleep(10)
        await page.screenshot(path="07_search_507_results.png")
        logger.info("📸 SAVED: 07_search_507_results.png")
        
        # Step 9: Find 507/*/6 in the results and click the + button
        logger.info("🎯 Looking for 507/*/6 in the results table...")
        
        try:
            # Look for table rows or grid items containing 507/*/6
            # Try multiple selectors to find the entry
            row_selectors = [
                "tr:has-text('507/*/6')",
                "tr:has-text('507/ */6')",
                "tr:has-text('507/★/6')",
                "div:has-text('507/*/6')",
                "td:has-text('507/*/6')",
                "[class*='row']:has-text('507/*/6')",
                "[class*='card']:has-text('507/*/6')",
                "*:has-text('507/*/6')"  # Broad search
            ]
            
            target_row = None
            for selector in row_selectors:
                try:
                    rows = await page.locator(selector).all()
                    logger.info(f"Selector '{selector}' found {len(rows)} elements")
                    
                    for i, row in enumerate(rows):
                        try:
                            text = await row.text_content()
                            if text and ('507/*/6' in text or '507/ */6' in text or '507/★/6' in text or '507' in text and '/6' in text):
                                logger.info(f"🎯 Found potential 507/*/6 row {i+1}: {text[:100]}")
                                target_row = row
                                break
                        except:
                            continue
                    
                    if target_row:
                        break
                        
                except Exception as e:
                    logger.info(f"Selector {selector} error: {e}")
                    continue
            
            if target_row:
                logger.info("✅ Found 507/*/6 row, looking for + button...")
                
                # Look for + button in the same row
                plus_selectors = [
                    "button:has-text('+')",
                    "button[class*='plus']",
                    "i[class*='plus']",
                    "[class*='expand']",
                    "button[title*='expand' i]",
                    "button[title*='view' i]",
                    "button"  # Any button in the row
                ]
                
                plus_clicked = False
                for plus_selector in plus_selectors:
                    try:
                        # Try to find button within the row or nearby
                        plus_btn = target_row.locator(plus_selector).first
                        if await plus_btn.count() > 0 and await plus_btn.is_visible():
                            logger.info(f"✅ Found + button with selector: {plus_selector}")
                            await plus_btn.click()
                            await asyncio.sleep(3)
                            logger.info("✅ CLICKED + BUTTON!")
                            await page.screenshot(path="08_after_plus_click.png")
                            plus_clicked = True
                            break
                    except Exception as btn_e:
                        logger.info(f"Button selector {plus_selector} failed: {btn_e}")
                        continue
                
                if not plus_clicked:
                    logger.warning("⚠️ Could not find + button, trying to click the row itself...")
                    await target_row.click()
                    await asyncio.sleep(3)
                    await page.screenshot(path="08_after_row_click.png")
            else:
                logger.warning("⚠️ Could not find 507/*/6 in results")
                await page.screenshot(path="08_507_star_6_not_found.png")
                
        except Exception as e:
            logger.error(f"❌ Error finding 507/*/6: {e}")
            await page.screenshot(path="08_error_finding.png")
        
        # Step 10: Switch to MR tab (look in expanded content)
        logger.info("📋 Switching to MR tab...")
        try:
            await asyncio.sleep(5)  # Wait longer for panel to fully expand
            
            # First, log all visible tabs/buttons to debug
            all_tabs = await page.locator("a, button, [role='tab']").all()
            logger.info(f"🔍 Found {len(all_tabs)} clickable elements after expanding:")
            for i, tab in enumerate(all_tabs[:20]):  # Show first 20
                try:
                    text = await tab.text_content()
                    if text and len(text.strip()) > 0:
                        logger.info(f"  Element {i+1}: '{text.strip()}'")
                except:
                    pass
            
            # Try multiple selectors for MR/Mutation tab
            mr_selectors = [
                "a:has-text('MR')",
                "a:has-text('Mutation')", 
                "a:has-text('ಮ್ಯುಟೇಶನ್')",  # Kannada
                "button:has-text('MR')",
                "button:has-text('Mutation')",
                "[href*='mr' i]",
                "[href*='mutation' i]",
                "a[role='tab']",
                ".nav-tabs a",
                ".tab-content a",
                "[class*='tab'] a",
                "td a",  # Links in table cells
                "tr a"   # Links in table rows
            ]
            
            mr_clicked = False
            for selector in mr_selectors:
                try:
                    elements = await page.locator(selector).all()
                    logger.info(f"Selector '{selector}' found {len(elements)} elements")
                    
                    for elem in elements:
                        try:
                            text = await elem.text_content()
                            if text and ('MR' in text.upper() or 'MUTATION' in text.upper() or 'ಮ್ಯು' in text):
                                logger.info(f"✅ Found MR element with text: '{text}'")
                                if await elem.is_visible():
                                    await elem.click()
                                    await asyncio.sleep(3)
                                    logger.info("✅ Clicked MR tab")
                                    await page.screenshot(path="09_mr_tab_clicked.png")
                                    mr_clicked = True
                                    break
                        except:
                            continue
                    
                    if mr_clicked:
                        break
                        
                except Exception as e:
                    logger.info(f"Selector {selector} error: {e}")
                    continue
            
            if not mr_clicked:
                logger.warning("⚠️ MR tab not found, taking screenshot for debugging...")
                await page.screenshot(path="09_no_mr_tab.png")
                
        except Exception as e:
            logger.error(f"❌ MR tab error: {e}")
            await page.screenshot(path="09_mr_tab_error.png")
        
        # Step 11: Click eye icon (look for preview/view buttons)
        logger.info("👁 Looking for eye icon or view button...")
        try:
            await asyncio.sleep(3)
            
            # Log all buttons to debug
            all_buttons = await page.locator("button, a, i, [class*='icon']").all()
            logger.info(f"🔍 Found {len(all_buttons)} potential icon elements:")
            for i, btn in enumerate(all_buttons[:30]):
                try:
                    text = await btn.text_content() or ""
                    class_attr = await btn.get_attribute("class") or ""
                    title = await btn.get_attribute("title") or ""
                    combined = (text + class_attr + title).upper()
                    if any(x in combined for x in ['VIEW', 'EYE', 'PREVIEW', 'ಮ್ಯು']):
                        logger.info(f"  Potential icon {i+1}: text='{text}', class='{class_attr}', title='{title}'")
                except:
                    pass
            
            eye_selectors = [
                "i.fa-eye",
                "i.fa-eye-slash",
                "i[class*='eye']",
                "i[class*='view']",
                "button:has(i.fa-eye)",
                "button:has(i[class*='eye'])",
                "a:has(i.fa-eye)",
                "[title*='view' i]",
                "[title*='preview' i]",
                "[title*='ವೀಕ್ಷಣೆ' i]",  # Kannada for view
                "button[class*='view']",
                "button[class*='preview']",
                "a[class*='view']",
                ".fa-eye",
                ".fa-eye-slash",
                "button i",
                "a i"
            ]
            
            eye_clicked = False
            for selector in eye_selectors:
                try:
                    elements = await page.locator(selector).all()
                    logger.info(f"Eye selector '{selector}' found {len(elements)} elements")
                    
                    for elem in elements:
                        try:
                            if await elem.is_visible():
                                logger.info(f"✅ Found eye/view element with selector: {selector}")
                                await elem.click()
                                await asyncio.sleep(5)  # Wait for popup/modal
                                logger.info("✅ CLICKED EYE/VIEW BUTTON!")
                                await page.screenshot(path="10_preview_top.png")
                                eye_clicked = True
                                break
                        except:
                            continue
                    
                    if eye_clicked:
                        break
                        
                except Exception as e:
                    logger.info(f"Eye selector {selector} error: {e}")
                    continue
            
            if not eye_clicked:
                logger.warning("⚠️ Eye icon not found, but continuing...")
                await page.screenshot(path="10_no_eye_icon.png")
                # Take screenshot anyway as fallback
                await page.screenshot(path="10_preview_fallback.png")
            
            # Wait for data to load (check for loading indicator to disappear)
            logger.info("⏳ Waiting for MR data to fully load...")
            for attempt in range(20):  # Wait up to 40 seconds
                try:
                    # Check if loading text is still present
                    loading_text = await page.locator("text='Please Wait'").count()
                    if loading_text == 0:
                        logger.info(f"✅ Data loaded after {attempt+1} attempts")
                        break
                    logger.info(f"Waiting for data... attempt {attempt+1}")
                except:
                    pass
                await asyncio.sleep(2)
            
            await asyncio.sleep(5)  # Extra wait for safety
            logger.info("✅ Taking screenshot after data loaded")
            await page.screenshot(path="10_preview_top.png")
                
        except Exception as e:
            logger.error(f"❌ Eye icon error: {e}")
            await page.screenshot(path="10_eye_icon_error.png")
        
        # Step 12: Scroll and take bottom screenshot
        logger.info("📜 Scrolling to bottom...")
        try:
            # Try to find modal/popup content
            popup_selectors = [
                ".modal-body",
                ".modal-content",
                "[role='dialog']",
                ".popup",
                ".preview-content"
            ]
            
            for selector in popup_selectors:
                try:
                    popup = page.locator(selector).first
                    if await popup.count() > 0 and await popup.is_visible():
                        logger.info(f"✅ Found popup: {selector}")
                        # Scroll to bottom of popup
                        await popup.evaluate("el => el.scrollTop = el.scrollHeight")
                        await asyncio.sleep(2)
                        await page.screenshot(path="11_preview_bottom.png")
                        logger.info("✅ Screenshot saved: preview_bottom.png")
                        break
                except:
                    continue
            else:
                # Scroll entire page
                await page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(2)
                await page.screenshot(path="11_page_bottom.png")
                logger.info("✅ Screenshot saved: page_bottom.png")
                
        except Exception as e:
            logger.error(f"❌ Scroll error: {e}")
            await page.screenshot(path="11_scroll_error.png")
        
        # Step 13: Extract text for Kannada to English conversion
        logger.info("📝 Extracting Kannada text...")
        try:
            # Get text from the page or popup
            page_text = await page.locator("body").text_content()
            
            # Save raw text
            with open("kannada_text_raw.txt", "w", encoding="utf-8") as f:
                f.write(page_text)
            logger.info("✅ Saved raw Kannada text to kannada_text_raw.txt")
            
            # Try to extract and convert
            try:
                from extractor import extract_rtc_data
                input_data = {
                    "district": "MYSORE",
                    "taluk": "K.R.Nagar",
                    "hobli": "HOSAGRAHARA",
                    "village": "MANCHANAHALLI",
                    "survey_number": "507"
                }
                
                extracted = extract_rtc_data(page_text, input_data, "10_preview_top.png")
                
                import json
                with open("final_extracted_data.json", "w") as f:
                    json.dump(extracted, f, indent=2)
                
                logger.info("✅ Extracted data saved to final_extracted_data.json")
                logger.info(f"📊 Extracted data: {json.dumps(extracted, indent=2)}")
                
            except Exception as extract_error:
                logger.error(f"Extraction failed: {extract_error}")
                
        except Exception as e:
            logger.error(f"❌ Text extraction error: {e}")
        
        logger.info("⏳ Keeping browser open for 30 seconds...")
        await asyncio.sleep(30)
        
        logger.info("✅ Done! Check all the screenshots saved.")
        
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        await page.screenshot(path="error_final.png")
    finally:
        await browser.close()
        await playwright.stop()

if __name__ == "__main__":
    asyncio.run(extract_mr_properly())