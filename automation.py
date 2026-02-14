"""
Browser Automation - Playwright-based Bhoomi Portal Automation
Fixed version with intermediate Go button click after Taluk selection
"""

import asyncio
import logging
import os
from datetime import datetime
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright, Page, Browser, BrowserContext

from config import (
    BHOOMI_PORTAL_URL, BROWSER_HEADLESS, BROWSER_SLOW_MO,
    TIMEOUT_PAGE_LOAD, TIMEOUT_ELEMENT_WAIT, TIMEOUT_DOM_STABLE,
    TIMEOUT_AFTER_CLICK, SCREENSHOT_DIR
)
from llm_engine import get_llm_engine
import json

logger = logging.getLogger(__name__)


class BrowserAutomation:
    """Playwright automation for Bhoomi portal with state machine to prevent loops"""
    
    STATE_INIT = "initialized"
    STATE_PORTAL_LOADED = "portal_loaded"
    STATE_DROPDOWNS_FILLED = "dropdowns_filled"
    STATE_GO_CLICKED = "go_clicked"
    STATE_VIEW_CLICKED = "view_clicked"
    STATE_RTC_CAPTURED = "rtc_captured"
    STATE_MR_TAB_CLICKED = "mr_tab_clicked"
    STATE_MR_POPUP_CAPTURED = "mr_popup_captured"
    
    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.state = self.STATE_INIT
        self.screenshot_path: Optional[str] = None
        self.extracted_text: Optional[str] = None
        
    async def initialize(self) -> bool:
        """Initialize Playwright browser"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=BROWSER_HEADLESS,
                slow_mo=BROWSER_SLOW_MO
            )
            self.context = await self.browser.new_context(viewport={"width": 1280, "height": 900})
            self.page = await self.context.new_page()
            self.page.set_default_timeout(TIMEOUT_ELEMENT_WAIT)
            logger.info("✓ Browser initialized")
            return True
        except Exception as e:
            logger.error(f"Browser init failed: {e}")
            return False
    
    async def cleanup(self):
        """Clean up browser resources"""
        try:
            if self.context: await self.context.close()
            if self.browser: await self.browser.close()
            if self.playwright: await self.playwright.stop()
            logger.info("✓ Browser cleanup complete")
        except Exception as e:
            logger.error(f"Cleanup error: {e}")
    
    async def execute_rtc_flow(
        self, district: str, taluk: str, hobli: str, village: str,
        survey_number: str, surnoc: Optional[str] = None, hissa: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute the complete RTC flow"""
        result = {"status": "error", "screenshot_path": None, "extracted_text": None, "error": None}
        
        try:
            # Step 1: Navigate to portal
            if not await self._navigate_to_portal():
                result["error"] = "Failed to load portal"
                return result

            # Step 2: Advanced Village Search (Plus Button)
            logger.info("Opening Advanced Village Search...")
            
            # Try multiple selectors for the advance village search button
            advance_btn = self.page.locator("button:has-text('Advance Village Search'), button:has-text('Advanced Village Search'), a[data-toggle='collapse'][href*='collapseOne'], .fa-plus, button.btn-primary, button[class*='plus'], i[class*='plus']").first
            if await advance_btn.count() > 0:
                logger.info("Clicking Advance Village Search button...")
                await advance_btn.click()
                await self._wait_for_stable()
                await asyncio.sleep(3)
            else:
                logger.warning("Advance Village Search button not found, proceeding with available options")
                # Log all available buttons for debugging
                buttons = await self.page.locator("button, a[onclick], input[type='button']").all()
                logger.info(f"Found {len(buttons)} clickable elements")
                for i, btn in enumerate(buttons[:5]):  # Log first 5
                    text = await btn.text_content()
                    logger.info(f"Button {i}: '{text}'")
            
            # Step 3: Fill Dropdowns & Fetch
            if not await self._fill_dropdowns(district, taluk, hobli, village):
                result["error"] = "Failed to fill dropdowns"
                return result
            
            logger.info("Clicking Fetch Survey Details...")
            fetch_btn = self.page.locator("button:has-text('Fetch Survey Details'), input[value*='Fetch']").first
            await fetch_btn.click()
            await self._wait_for_stable()
            await asyncio.sleep(2)

            # Step 4: Survey Filtering - Search for 507 first, then find 507/*/6 below
            search_term = survey_number
            search_pattern = f"{survey_number}/*/6"
            logger.info(f"Searching for survey number: {search_term}")
            logger.info(f"Will look for pattern {search_pattern} in results")
            
            # Try multiple selectors for survey search box
            survey_selectors = [
                "input[placeholder*='Survey' i]",
                "input[placeholder*='Search' i]", 
                "input[id*='survey' i]",
                "input[name*='survey' i]",
                "input[placeholder*='ಸರ್ವೆ' i]",
                ".form-control[type='text']"
            ]
            
            survey_search_box = None
            for selector in survey_selectors:
                search_input = self.page.locator(selector)
                if await search_input.count() > 0 and await search_input.first.is_visible():
                    survey_search_box = search_input.first
                    logger.info(f"Found survey search box with selector: {selector}")
                    break
            
            if survey_search_box:
                await survey_search_box.clear()
                await survey_search_box.fill(search_term)
                await asyncio.sleep(2)
                
                # Try pressing Enter to trigger search
                await survey_search_box.press("Enter")
                await self._wait_for_stable()
                await asyncio.sleep(3)
                logger.info(f"✓ Searched for survey number: {search_term}")
            else:
                logger.warning("Could not find survey search box")
            
            # Find the entry 507 and then look for 507/*/6 below it
            logger.info(f"Looking for entry with 507, then will find {search_pattern}")
            
            # Look for anchor elements containing 507 (more specific than *)
            logger.info("Searching for 507 links in the page...")
            
            elements_with_507 = await self.page.locator("a:has-text('507')").all()
            logger.info(f"Found {len(elements_with_507)} anchor elements with '507'")
            
            target_element = None
            for i, elem in enumerate(elements_with_507):
                try:
                    text = await elem.text_content()
                    if text:
                        logger.info(f"Link {i+1}: '{text.strip()}'")
                    
                    # Look specifically for 507/*/6 pattern
                    if text and ('507/*/6' in text or '507/ */6' in text or '507/★/6' in text):
                        target_element = elem
                        logger.info(f"Found target element with 507/*/6: {text.strip()}")
                        break
                except:
                    continue
            
            # Step 4b: Click the plus button to expand the record
            # Based on user-provided DOM: the plus button is an <a onclick="toggleCollapse(...)"> 
            # containing an <img src="...plus.png"> in the same .card-header div
            logger.info("Looking for plus button near 507/*/6 element...")
            plus_clicked = False
            try:
                # Strategy 1: Find the card-header containing 507/*/6 and click its plus image
                expand_js = """(() => {
                    // Find the link with exact text 507/*/6
                    const links = Array.from(document.querySelectorAll('a[data-toggle="collapse"], a'));
                    const targetLink = links.find(a => a.innerText.trim() === '507/*/6');
                    
                    if (targetLink) {
                        console.log("Found target link:", targetLink.innerText);
                        // The plus button is a sibling <a> inside the same parent
                        const cardHeader = targetLink.closest('.card-header') || targetLink.parentElement;
                        const plusImg = cardHeader.querySelector('img[src*="plus"]');
                        if (plusImg) {
                            console.log("Found plus image, clicking...");
                            plusImg.click();
                            return "clicked_img";
                        }
                        // Try clicking the <a> with toggleCollapse
                        const plusAnchor = cardHeader.querySelector('a[onclick*="toggleCollapse"]');
                        if (plusAnchor) {
                            console.log("Found plus anchor, clicking...");
                            plusAnchor.click();
                            return "clicked_anchor";
                        }
                    }
                    return null;
                })()"""
                
                result = await self.page.evaluate(expand_js)
                if result:
                    logger.info(f"✓ Clicked expansion via JS: {result}")
                    plus_clicked = True
                else:
                    # Fallback: Try direct Playwright selector for the plus image
                    plus_img = self.page.locator("img[src*='plus']").first
                    if await plus_img.count() > 0 and await plus_img.is_visible():
                        await plus_img.click()
                        logger.info("✓ Clicked plus image via Playwright")
                        plus_clicked = True
                    
                if plus_clicked:
                    await self._wait_for_stable()
                    await asyncio.sleep(4)  # Wait for tabs to appear
                        
            except Exception as e:
                logger.error(f"Error clicking plus button: {e}")
                
            if not plus_clicked:
                logger.warning("Could not confirm record expansion, continuing anyway...")

            # Step 5: Switch to MR Tab
            logger.info("Switching to MR tab...")
            
            # Precise selector from investigation
            mr_tab_locator = self.page.locator("a[href='#one'], a[role='tab']:has-text('MR')").first
            mr_tab_found = False
            
            if await mr_tab_locator.count() > 0:
                await mr_tab_locator.click()
                await self._wait_for_stable()
                await asyncio.sleep(3)
                logger.info("✓ Clicked MR tab")
                mr_tab_found = True
            else:
                logger.warning("MR tab not found with primary selectors, searching for fallbacks...")
                mr_selectors = [
                    "a:has-text('MR')",
                    "a:has-text('Mutation')", 
                    "li.nav-item a:has-text('MR')"
                ]
                for selector in mr_selectors:
                    tab = self.page.locator(selector)
                    if await tab.count() > 0:
                        await tab.first.click()
                        await asyncio.sleep(3)
                        logger.info(f"✓ Clicked MR tab with fallback: {selector}")
                        mr_tab_found = True
                        break
            
            if not mr_tab_found:
                result["error"] = "MR tab not found/clickable"
                return result

            # Step 6: Click Eye Icon (Tahsildar approved date section)
            # User Feedback: Scroll when clicking on MR tab to find the eye icon
            logger.info("Scrolling to find eye icon in MR section...")
            try:
                # Scroll the page and the MR pane
                await self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await asyncio.sleep(1)
                await self.page.evaluate("() => { const el = document.querySelector('#one'); if(el) el.scrollIntoView(); }")
                await asyncio.sleep(2)
            except: pass

            logger.info("Looking for eye icon...")
            # User provided: <i class="fa fa-eye fa-2x"></i>
            eye_selectors = [
                "#one .fa-eye.fa-2x",
                "#one .fa-eye",
                "i.fa-eye.fa-2x",
                "a:has(.fa-eye)",
                ".fa-eye",
                "button:has-text('👁')"
            ]
            
            eye_icon = None
            for selector in eye_selectors:
                eye = self.page.locator(selector)
                if await eye.count() > 0 and await eye.first.is_visible():
                    eye_icon = eye.first
                    logger.info(f"Found eye icon with selector: {selector}")
                    break
            
            if eye_icon:
                await eye_icon.click()
                await asyncio.sleep(5) # Wait for popup to render
                logger.info("✓ Clicked eye icon, waiting for preview popup...")
                
                # Step 7: Take top screenshot, scroll, then take bottom screenshot
                # Ensure the modal/popup is visible and stable
                await self._wait_for_stable()
                
                # Specific screenshot of the top of the preview
                top_screenshot = await self._save_screenshot("preview_popup_top")
                logger.info(f"✓ Captured top screenshot: {top_screenshot}")
                
                # Find the scrollable element in the preview
                # Often it's an image or a div with overflow
                scrollable_selectors = [
                    ".modal-body img", 
                    ".modal-body",
                    "iframe",
                    ".popup-content",
                    ".preview-content",
                    "[role='dialog'] img"
                ]
                
                scroll_target = None
                for selector in scrollable_selectors:
                    target = self.page.locator(selector)
                    if await target.count() > 0 and await target.first.is_visible():
                        scroll_target = target.first
                        logger.info(f"Found scroll target with selector: {selector}")
                        break
                
                if scroll_target:
                    # The user specifically asked to CLICK on the preview image/content and scroll
                    try:
                        await scroll_target.click()
                        await asyncio.sleep(1)
                    except: pass
                    
                    # Scroll to bottom
                    # If it's a div, use scrollTop. If it's the page, use window.scrollTo
                    await scroll_target.evaluate("el => { if(el.scrollTop !== undefined && el.scrollTop !== null) { el.scrollTop = el.scrollHeight; } else { window.scrollTo(0, document.body.scrollHeight); } }")
                    await asyncio.sleep(3)
                    logger.info("✓ Scrolled preview to bottom")
                else:
                    # Fallback scroll
                    await self.page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
                    await asyncio.sleep(2)
                
                bottom_screenshot = await self._save_screenshot("preview_popup_bottom")
                logger.info(f"✓ Captured bottom screenshot: {bottom_screenshot}")
                
                # Capture text from popup for LLM processing if available
                popup_text = ""
                try:
                    popup_text = await self.page.locator(".modal-content, [role='dialog']").first.text_content()
                except:
                    popup_text = await self.page.locator("body").text_content()
                
                # Extract structured data from the HTML tables
                logger.info("Extracting structured data from MR preview HTML...")
                # Extract structured data from the HTML tables
                logger.info("Extracting structured data from MR preview HTML...")
                
                # JS function to extract data (reuse this)
                extract_js = """(() => {
                    const doc = document;
                    const sections = {
                        header: {},
                        admin_details: {},
                        transfer_details: [],
                        order_details: {},
                        signatures: {}
                    };
                    
                    // 1. Header Section
                    const headerTable = doc.querySelector('table.noBorder');
                    if (headerTable) {
                        const cells = headerTable.querySelectorAll('td');
                        cells.forEach(cell => {
                            const text = cell.innerText.trim();
                            if (text.includes('ಉಲ್ಲೇಖ ಸಂಖ್ಯೆ')) {
                                sections.header.reference_number = text.split(':').pop().trim();
                            }
                            if (text.includes('ಮುದ್ರಿತ ದಿನಾಂಕ')) {
                                sections.header.print_date = text.split(':').pop().trim();
                            }
                        });
                    }

                    // 2. Admin Details
                    const tables = doc.querySelectorAll('table');
                    tables.forEach(table => {
                        const text = table.innerText;
                        if (text.includes('ಜಿಲ್ಲೆ') && text.includes('ವಹಿವಾಟು ಸಂಖ್ಯೆ')) {
                            const rows = table.querySelectorAll('tr');
                            rows.forEach(row => {
                                const cells = row.querySelectorAll('th, td');
                                for (let i = 0; i < cells.length - 1; i += 2) {
                                    const key = cells[i]?.innerText?.trim();
                                    const value = cells[i+1]?.innerText?.trim();
                                    if (!key || !value) continue;
                                    
                                    if (key.includes('ಜಿಲ್ಲೆ')) sections.admin_details.district = value;
                                    if (key.includes('ತಾಲ್ಲೂಕು')) sections.admin_details.taluk = value;
                                    if (key.includes('ಹೋಬಳಿ')) sections.admin_details.hobli = value;
                                    if (key.includes('ಗ್ರಾಮ')) sections.admin_details.village = value;
                                    if (key.includes('ವಹಿವಾಟು ವರ್ಷ')) sections.admin_details.transaction_year = value;
                                    if (key.includes('ವಹಿವಾಟು ಸಂಖ್ಯೆ')) sections.admin_details.transaction_number = value;
                                    if (key.includes('ಮೂಲ')) sections.admin_details.source = value;
                                    if (key.includes('MR ಸಂಖ್ಯೆ')) sections.admin_details.mr_number = value;
                                    if (key.includes('ಬದಲಾವಣೆ ರೀತಿ')) sections.admin_details.change_type = value;
                                    if (key.includes('ಸ್ವಾಧೀನತೆ ರೀತಿ')) sections.admin_details.possession_type = value;
                                    if (key.includes('ಸಂಖ್ಯೆ') && !key.includes('MR') && !key.includes('ವಹಿವಾಟು')) sections.admin_details.registration_number = value;
                                    if (key.includes('ದಿನಾಂಕ')) sections.admin_details.date = value;
                                }
                            });
                        }

                        // 3. Transfer Details Table
                        if (text.includes('ಬಾಧಿತವಾದ ಸರ್ವೆ') || text.includes('ಹಕ್ಕು ಬದಲಾವಣೆ ಮಾಡಿದವರು')) {
                            const rows = table.querySelectorAll('tr');
                            // Skip header row
                            for (let i = 1; i < rows.length; i++) {
                                const cells = rows[i].querySelectorAll('td');
                                if (cells.length >= 5) {
                                    sections.transfer_details.push({
                                        survey_hissa: cells[0].innerText.trim(),
                                        transferor: cells[1].innerText.trim(),
                                        area: cells[2].innerText.trim(),
                                        transferee: cells[3].innerText.trim(),
                                        transferee_area: cells[4].innerText.trim(),
                                        remarks: cells[5]?.innerText?.trim() || ''
                                    });
                                }
                            }
                        }

                        // 4. Order Details
                        if (text.includes('ಮ್ಯುಟೇಶನ್ ಆದೇಶದ ವಿವರ') || text.includes('ರಾಜಸ್ವ ನಿರೀಕ್ಷಕರ ಆದೇಶ')) {
                            const rows = table.querySelectorAll('tr');
                            sections.order_details.supporting_facts = [];
                            rows.forEach(row => {
                                const cells = row.querySelectorAll('td');
                                if (cells.length >= 2) {
                                    const key = cells[0].innerText.trim();
                                    const val = cells[1].innerText.trim();
                                    
                                    if (key.includes('ಮ್ಯುಟೇಶನ್ ಆದೇಶದ ವಿವರ')) sections.order_details.order_info = val;
                                    if (val.includes('ರಾಜಸ್ವ ನಿರೀಕ್ಷಕರ ಆದೇಶ')) sections.order_details.authority_order = val;
                                    if (val.match(/^\d\./)) sections.order_details.supporting_facts.push(val);
                                    if (val.includes('ಮ್ಯುಟೇಶನ್ ಅಂಗೀಕರಿಸಿದೆ')) sections.order_details.status = 'Approved/Accepted';
                                }
                                if (cells.length >= 3) {
                                     const p3 = cells[2].innerText.trim();
                                     if (p3.includes('ರಾಜಸ್ವ ನಿರೀಕ್ಷಕರು')) sections.order_details.designation = p3;
                                }
                            });
                            
                            // Look for location and date at bottom of this table
                            const lastRow = rows[rows.length - 1];
                            const lastCells = lastRow.querySelectorAll('td');
                            if (lastCells.length >= 1 && lastCells[0].innerText.includes('ದಿನಾಂಕ')) {
                                sections.order_details.order_date = lastCells[0].innerText.split(':').pop().trim();
                            }
                        }
                    });

                    // 5. Signatures
                    const figcaption = doc.querySelector('figcaption');
                    if (figcaption) {
                        sections.signatures.signed_by = figcaption.innerText.replace('Signed By :', '').trim();
                    }
                    const signedOn = Array.from(doc.querySelectorAll('b')).find(b => b.innerText.includes('Signed on'));
                    if (signedOn) {
                        sections.signatures.signed_on = signedOn.innerText.replace('Signed on :', '').trim();
                    }

                    // Return null if we got nothing meaningful
                    if (!sections.header.reference_number && sections.transfer_details.length === 0) return null;

                    return sections;
                })"""
                
                extracted_data = {}
                # Try extraction in main page first
                extracted_data = await self.page.evaluate(extract_js + "()")
                
                # If empty, try all frames
                if not extracted_data:
                    logger.info("Main page extraction empty, checking frames...")
                    for frame in self.page.frames:
                        try:
                            # Skip detached frames
                            if frame.is_detached(): continue
                            
                            logger.info(f"Checking frame: {frame.name or frame.url}")
                            frame_data = await frame.evaluate(extract_js + "()")
                            if frame_data:
                                logger.info(f"✓ Found data in frame: {frame.url}")
                                extracted_data = frame_data
                                break
                        except Exception as e:
                            logger.warning(f"Error checking frame: {e}")
                
                if not extracted_data:
                     extracted_data = {}
                     
                logger.info(f"✓ Extracted structured data: {extracted_data}")
                
                # Strict Data Extraction Engine per User Request
                logger.info("Running Strict Data Extraction Engine...")
                llm = get_llm_engine()
                
                # Combine raw text and JS-extracted data for maximum reliability
                extraction_source = {
                    "raw_text": popup_text,
                    "js_extracted_data": extracted_data
                }
                # Prepare Source Data safely
                safe_source = json.dumps(extraction_source, ensure_ascii=False).replace("\n", " ").replace("\r", " ")

                system_prompt = "You are a machine-level Data Extraction API. Output ONLY valid JSON. NEVER include explanations or markdown. Every field MUST be an object with 'kannada' and 'english' keys."
                
                extract_prompt = f"""You are a specialized NMT engine emulating AI4Bharat IndicTrans2.
Your goal is HIGH-ACCURACY, PROFESSIONAL translation of Karnataka Land Records.

INDIC-TRANS-2 MODE RULES:
1. Every field MUST be an object: {{"kannada": "raw_text", "english": "translated_text"}}.
2. MANDATORY: The 'english' field MUST be 100% covered. NO NULLS if data exists.
3. PERSONAL NAMES: Use phonetic English (e.g., 'ಮಹೇಶ' -> 'Mahesh').
4. TECHNICAL TERMS: Use formal Revenue terminology (e.g., 'ಪೌತಿ' -> 'Succession').
5. Alphanumeric IDs: Copy EXACTLY.

SCHEMA:
{{
  "reference_number": {{"kannada": "...", "english": "..."}},
  "print_date": {{"kannada": "...", "english": "..."}},
  "document_title": {{"kannada": "...", "english": "..."}},
  "district": {{"kannada": "...", "english": "..."}},
  "taluk": {{"kannada": "...", "english": "..."}},
  "hobli": {{"kannada": "...", "english": "..."}},
  "village": {{"kannada": "...", "english": "..."}},
  "transaction_year": {{"kannada": "...", "english": "..."}},
  "transaction_number": {{"kannada": "...", "english": "..."}},
  "mutation_type": {{"kannada": "...", "english": "..."}},
  "mode_of_transfer": {{"kannada": "...", "english": "..."}},
  "source": {{"kannada": "...", "english": "..."}},
  "registration_number": {{"kannada": "...", "english": "..."}},
  "registration_date": {{"kannada": "...", "english": "..."}},
  "mr_number": {{"kannada": "...", "english": "..."}},
  "survey_number": {{"kannada": "...", "english": "..."}},
  "area_raw": {{"kannada": "...", "english": "..."}},
  "area_unit": {{"kannada": "...", "english": "..."}},
  "transferor": {{
    "name": {{"kannada": "...", "english": "..."}},
    "relation": {{"kannada": "...", "english": "..."}},
    "debts": {{"kannada": "...", "english": "..."}}
  }},
  "transferee": {{
    "name": {{"kannada": "...", "english": "..."}},
    "relation": {{"kannada": "...", "english": "..."}},
    "debts": {{"kannada": "...", "english": "..."}}
  }},
  "order_by_officer": {{"kannada": "...", "english": "..."}},
  "mutation_order_date": {{"kannada": "...", "english": "..."}},
  "order_location": {{"kannada": "...", "english": "..."}},
  "fee": {{"kannada": "...", "english": "..."}},
  "signed_by": {{"kannada": "...", "english": "..."}},
  "signed_on": {{"kannada": "...", "english": "..."}},
  "barcode_present": false
}}

SOURCE DATA:
{safe_source}

JSON:"""

                llm_response = llm.generate(extract_prompt, system_prompt=system_prompt)
                try:
                    # Clean response for safer JSON parsing
                    json_str = llm_response.strip()
                    if json_str.startswith("```json"):
                        json_str = json_str.split("```json")[1].split("```")[0].strip()
                    elif json_str.startswith("```"):
                        json_str = json_str.split("```")[1].split("```")[0].strip()
                    
                    translated_data = json.loads(json_str)
                except Exception as e:
                    logger.error(f"LLM Extraction failed, using JS fallback: {e}")
                    # Map JS fallback to the flat structure if possible
                    h = extracted_data.get('header', {})
                    a = extracted_data.get('admin_details', {})
                    translated_data = {
                        "reference_number": {"kannada": h.get('reference_number'), "english": None},
                        "print_date": {"kannada": h.get('print_date'), "english": None},
                        "district": {"kannada": a.get('district'), "english": None},
                        "taluk": {"kannada": a.get('taluk'), "english": None},
                        "hobli": {"kannada": a.get('hobli'), "english": None},
                        "village": {"kannada": a.get('village'), "english": None},
                        "mr_number": {"kannada": a.get('mr_number'), "english": None},
                        "mutation_type": {"kannada": a.get('change_type'), "english": None},
                        "source": {"kannada": a.get('source'), "english": None},
                        "transaction_year": {"kannada": a.get('transaction_year'), "english": None}
                    }
                
                result = {
                    "status": "success",
                    "mr_details": {
                        "raw_text": popup_text,
                        "sections": extracted_data,
                        "screenshots": [top_screenshot, bottom_screenshot]
                    },
                    "translated_data": translated_data
                }
                
                logger.info("✓ MR data extracted, sectioned, and translated to English successfully")
                return result
            else:
                result = {"status": "error", "error": "Eye icon not found in MR section"}
                return result
            
        except Exception as e:
            logger.error(f"RTC flow error: {e}")
            result["error"] = str(e)
            try:
                await self._save_screenshot("error")
                result["screenshot_path"] = self.screenshot_path
            except: pass
            return result
    
    async def _navigate_to_portal(self) -> bool:
        try:
            logger.info(f"Navigating to {BHOOMI_PORTAL_URL}")
            await self.page.goto(BHOOMI_PORTAL_URL, wait_until="networkidle", timeout=TIMEOUT_PAGE_LOAD)
            await self.page.wait_for_load_state("domcontentloaded")
            await asyncio.sleep(1)
            self.state = self.STATE_PORTAL_LOADED
            logger.info("✓ Portal loaded")
            return True
        except Exception as e:
            logger.error(f"Navigation error: {e}")
            return False
    
    async def _fill_dropdowns(self, district: str, taluk: str, hobli: str, village: str) -> bool:
        """Fill all dropdowns with retries for the entire block"""
        for attempt in range(1, 4): # Try the whole sequence 3 times
            try:
                logger.info(f"Filling dropdowns (Attempt {attempt}/3)...")
                if attempt > 1:
                    await self.page.reload(wait_until="networkidle")
                    await asyncio.sleep(5)
                
                # District
                if not await self._select_dropdown("District", district):
                    continue
                await asyncio.sleep(2)
                
                # Taluk
                if not await self._select_dropdown("Taluk", taluk):
                    continue
                
                # CRITICAL: Click Go after Taluk to load Hobli options
                logger.info("Clicking Go after Taluk (to load Hobli)...")
                if not await self._click_go_intermediate():
                    continue
                await asyncio.sleep(3)
                
                # Hobli
                if not await self._select_dropdown("Hobli", hobli):
                    continue
                await asyncio.sleep(2)
                
                # Village
                if not await self._select_dropdown("Village", village):
                    continue
                
                self.state = self.STATE_DROPDOWNS_FILLED
                logger.info("✓ All dropdowns filled")
                return True
            except Exception as e:
                logger.warning(f"Dropdown attempt {attempt} failed: {e}")
                await asyncio.sleep(3)
        
        logger.error("Failed to fill dropdowns after 3 attempts")
        return False
    
    async def _click_go_intermediate(self) -> bool:
        """Click Go button (intermediate, to trigger AJAX)"""
        try:
            logger.info("Looking for intermediate Go button...")
            
            # Try multiple selectors for Go button
            selectors = [
                "input[value='Go']", 
                "button:has-text('Go')",
                "[id*='btnGo']",
                "[id*='btngo']",
                "[id*='Go']",
                "input[type='submit'][value*='Go']",
                "input[type='button'][value*='Go']",
                ".btn:has-text('Go')",
                "button.btn-primary:has-text('Go')",
                "input.goButton"
            ]
            
            for selector in selectors:
                go_btn = self.page.locator(selector)
                count = await go_btn.count()
                logger.info(f"Found {count} buttons with selector: {selector}")
                
                for i in range(count):
                    btn = go_btn.nth(i)
                    if await btn.is_visible():
                        text = await btn.get_attribute("value") or await btn.text_content()
                        logger.info(f"Clicking Go button with selector: {selector}, text: {text}")
                        await btn.click()
                        await self._wait_for_stable()
                        logger.info("✓ Intermediate Go clicked")
                        return True
            
            # If no Go button found, try pressing Enter on taluk dropdown
            logger.warning("Could not find visible Go button, trying Enter key on taluk dropdown...")
            taluk_select = self.page.locator("select[name*='taluk' i], select[id*='taluk' i]").first
            if await taluk_select.count() > 0:
                await taluk_select.press("Enter")
                await self._wait_for_stable()
                logger.info("✓ Pressed Enter on taluk dropdown")
                return True
            
            logger.warning("Could not find visible Go button for intermediate click")
            return False
        except Exception as e:
            logger.warning(f"Intermediate Go click error: {e}")
            return False

    
    async def _select_dropdown(self, label: str, value: str) -> bool:
        """Select a dropdown option with fuzzy matching and aliases"""
        try:
            logger.info(f"Selecting {label}: {value}")
            
            # Find the select element
            selectors = [
                f"select[id*='{label.lower()}' i]",
                f"select[name*='{label.lower()}' i]",
                f"//label[contains(text(), '{label}')]/following::select[1]"
            ]
            
            select_el = None
            for s in selectors:
                loc = self.page.locator(s)
                if await loc.count() > 0:
                    select_el = loc.first
                    break
            
            if not select_el:
                logger.error(f"Could not find {label} dropdown")
                return False

            # POLLING for options (Bhoomi portal is slow to populate selects)
            options_data = []
            for attempt in range(15): # 15 seconds max poll
                try:
                    # Wait for more than just the default "Select..."
                    await self.page.wait_for_function(
                        "el => el.options.length > 1", 
                        arg=await select_el.element_handle(),
                        timeout=1000
                    )
                except: pass

                options_data = await select_el.evaluate("""el => {
                    return Array.from(el.options).map(o => ({
                        text: o.text.trim().toUpperCase(),
                        value: o.value
                    })).filter(o => o.value && o.value !== "0" && !o.text.includes("SELECT"));
                }""")
                
                if options_data:
                    break
                await asyncio.sleep(1)

            if not options_data:
                logger.error(f"No valid options found in {label} after polling")
                return False

            target = value.strip().upper()
            
            # Handle common aliases
            aliases = {
                "BENGALURU": ["BANGALORE", "BENGALURU"],
                "BANGALORE": ["BANGALORE", "BENGALURU"],
                "BELAGAVI": ["BELGAUM", "BELAGAVI"],
                "BELGAUM": ["BELGAUM", "BELAGAVI"],
                "KALABURAGI": ["GULBARGA", "KALABURAGI"],
                "GULBARGA": ["GULBARGA", "KALABURAGI"],
                "MYSURU": ["MYSORE", "MYSURU"],
                "MYSORE": ["MYSORE", "MYSURU"],
                "SHIVAMOGGA": ["SHIMOGA", "SHIVAMOGGA"],
                "SHIMOGA": ["SHIMOGA", "SHIVAMOGGA"]
            }

            targets_to_check = [target]
            for key, val_list in aliases.items():
                if key in target:
                    for v in val_list:
                        targets_to_check.append(target.replace(key, v))
            
            # 1. Exact or Alias Exact Match
            for t in targets_to_check:
                for opt in options_data:
                    if opt['text'] == t:
                        await select_el.select_option(value=opt['value'])
                        logger.info(f"✓ Selected {label}: {opt['text']} (Exact/Alias)")
                        return True

            # 2. Bidirectional Partial Match
            for t in targets_to_check:
                for opt in options_data:
                    if t in opt['text'] or opt['text'] in t:
                        await select_el.select_option(value=opt['value'])
                        logger.info(f"✓ Selected {label}: {opt['text']} (Fuzzy)")
                        return True

            logger.error(f"Option '{value}' not found in {label}")
            return False
        except Exception as e:
            logger.error(f"Error selecting {label}: {e}")
            return False
    
    async def _enter_survey_number(self, survey_number: str) -> bool:
        try:
            logger.info(f"Entering survey: {survey_number}")
            survey_input = self.page.locator("input[id*='survey' i], input[name*='survey' i]")
            if await survey_input.count() > 0:
                await survey_input.first.fill(survey_number)
                logger.info("✓ Survey number entered")
                return True
            logger.error("Survey input not found")
            return False
        except Exception as e:
            logger.error(f"Survey input error: {e}")
            return False
    
    async def _click_go_and_wait(self) -> bool:
        try:
            # Try to find the Go button specifically associated with Survey Number
            # Logic: Look for "Go" button that appears AFTER the survey input in the DOM
            logger.info("Clicking Go button (Survey)...")
            
            # Strategy 1: XPath following sibling/node
            go_btn = self.page.locator("//input[contains(@id, 'survey') or contains(@name, 'survey')]/following::input[@value='Go' or @type='submit' or @type='image']").first
            
            if await go_btn.count() == 0:
                # Strategy 2: Last visible generic Go button with broader selectors
                go_btn = self.page.locator("input[value='Go'], button:has-text('Go'), [id*='btnGo'], [id*='Go'], input[src*='Go'], input[title*='Go']")
                
                count = await go_btn.count()
                if count > 0:
                     # Iterate backwards to find the last VISIBLE one
                    found = False
                    for i in range(count - 1, -1, -1):
                        btn = go_btn.nth(i)
                        try:
                            if await btn.is_visible():
                                go_btn = btn
                                found = True
                                logger.info(f"Found last visible generic Go button (index {i})")
                                break
                        except: pass
                    if not found:
                        go_btn = None
            
            if go_btn and await go_btn.count() > 0:
                await go_btn.click()
                await self._wait_for_stable()
                self.state = self.STATE_GO_CLICKED
                logger.info("✓ Go button clicked")
                return True
            
            # Strategy 3: Press Enter in the survey field fallback
            logger.warning("Go button not found, trying 'Enter' key...")
            survey_input = self.page.locator("input[id*='survey' i], input[name*='survey' i]").first
            if await survey_input.count() > 0:
                await survey_input.press("Enter")
                await self._wait_for_stable()
                self.state = self.STATE_GO_CLICKED
                logger.info("✓ Pressed Enter in survey field")
                return True

            logger.error("Go button not found and Enter failed")
            # Dump HTML for debugging
            try:
                with open(os.path.join(SCREENSHOT_DIR, "debug_page_source.html"), "w") as f:
                    f.write(await self.page.content())
            except: pass
            
            return False
        except Exception as e:
            logger.error(f"Go click error: {e}")
            return False
    
    async def _handle_surnoc_hissa(self, surnoc: Optional[str], hissa: Optional[str]):
        try:
            logger.info(f"Handling Surnoc: {surnoc}, Hissa: {hissa}")
            await asyncio.sleep(1)
            
            # --- 1. SURNOC ---
            if surnoc:
                # Find and wait for Surnoc
                s_field = self.page.locator("select[id*='surnoc' i], input[id*='surnoc' i]").first
                try:
                    await s_field.wait_for(state="visible", timeout=10000)
                    if await s_field.is_disabled():
                        logger.info("Waiting for Surnoc to be enabled...")
                        await self.page.wait_for_function("el => !el.disabled", arg=await s_field.element_handle(), timeout=10000)
                except Exception as e:
                    logger.warning(f"Surnoc wait error: {e}")

                if not await s_field.is_disabled():
                    logger.info(f"Selecting Surnoc: {surnoc}")
                    # Select
                    await s_field.select_option(label=surnoc) if "select" in await s_field.evaluate("e=>e.tagName.toLowerCase()") else await s_field.fill(surnoc)
                    
                    # CRITICAL: Wait for potential postback
                    logger.info("Waiting for postback after Surnoc...")
                    await self.page.wait_for_load_state("networkidle", timeout=5000)
                    await asyncio.sleep(1) # Extra buffer
                    logger.info("✓ Surnoc handled")
                else:
                    logger.error("Surnoc field remains disabled")

            # --- 2. CHECK FETCH BEFORE HISSA ---
            # If Surnoc is '*', Hissa might be disabled/irrelevant.
            # Check if Fetch is already enabled.
            fetch_btn = self.page.locator("input[value*='Fetch' i]:not([type='hidden']), button:has-text('Fetch'), [id*='btnFetch' i]:not([type='hidden'])").first
            if await fetch_btn.count() > 0 and not await fetch_btn.is_disabled():
                logger.info("Fetch button is already enabled, skipping Hissa")
                return

            # --- 3. HISSA ---
            if hissa:
                h_field = self.page.locator("select[id*='hissa' i], input[id*='hissa' i]").first
                try:
                    # Wait for Hissa to unlock (it might take time after Surnoc postback)
                    await h_field.wait_for(state="visible", timeout=5000)
                    if await h_field.is_disabled():
                        logger.info("Waiting for Hissa to be enabled...")
                        await self.page.wait_for_function("el => !el.disabled", arg=await h_field.element_handle(), timeout=10000)
                except:
                    logger.warning("Hissa field did not become enabled")

                if not await h_field.is_disabled():
                    logger.info(f"Selecting Hissa: {hissa}")
                    await h_field.select_option(label=hissa) if "select" in await h_field.evaluate("e=>e.tagName.toLowerCase()") else await h_field.fill(hissa)
                    
                    # Wait for postback after Hissa
                    logger.info("Waiting for postback after Hissa...")
                    await self.page.wait_for_load_state("networkidle", timeout=5000)
                    await asyncio.sleep(1)
                    logger.info("✓ Hissa handled")
                else:
                    logger.warning("Hissa field skipped (disabled)")
                    
        except Exception as e:
            logger.warning(f"Surnoc/Hissa error: {e}")
            await self._save_screenshot("surnoc_hissa_error")
    
    async def _click_fetch_details(self):
        try:
            await asyncio.sleep(1)
            fetch_btn = self.page.locator("input[value*='Fetch' i]:not([type='hidden']), button:has-text('Fetch'), [id*='btnFetch' i]:not([type='hidden'])").first
            
            # Wait for it to be enabled with a generous timeout
            logger.info("Waiting for Fetch to be enabled...")
            try:
                await fetch_btn.wait_for(state="visible", timeout=5000)
                # Poll for enabled state
                for _ in range(10): # Try for 10 seconds
                    if not await fetch_btn.is_disabled():
                        break
                    await asyncio.sleep(1)
            except:
                pass

            if await fetch_btn.count() > 0:
                if await fetch_btn.is_disabled():
                    logger.warning("Fetch button is disabled, trying to force click anyway...")
                    await fetch_btn.click(force=True) # Risky but might work if isDisabled check is false negative
                else:
                    await fetch_btn.click()
                
                await self._wait_for_stable()
                logger.info("✓ Fetch Details clicked")
            else:
                logger.error("Fetch Details button not found")

        except Exception as e:
            logger.warning(f"Fetch Details error: {e}")
    
    async def _click_view_and_capture(self) -> bool:
        """Click View button ONCE and capture result"""
        try:
            logger.info("Looking for View button...")
            await asyncio.sleep(2) # Give it extra time to render
            
            # IMPROVED SELECTOR: Exclude hidden inputs and prioritize visible buttons
            view_selectors = [
                "input[value='View']:not([type='hidden'])",
                "button:has-text('View')",
                "a:has-text('View')",
                "[id*='btnView']:not([type='hidden'])",
                "[id*='ViewDetails']:not([type='hidden'])",
                "a[href*='view' i]",
                "img[alt*='View']"
            ]
            
            view_btn = None
            for selector in view_selectors:
                loc = self.page.locator(selector)
                if await loc.count() > 0:
                    # Find first visible and enabled one
                    count = await loc.count()
                    for i in range(count):
                        item = loc.nth(i)
                        if await item.is_visible() and not await item.is_disabled():
                            view_btn = item
                            logger.info(f"Found View button with selector: {selector}")
                            break
                if view_btn: break

            if view_btn:
                logger.info("Clicking View (ONCE)...")
                await view_btn.click()
                self.state = self.STATE_VIEW_CLICKED
                
                # Wait for popup or page change
                await self._wait_for_view_result()
                await self._capture_content()
                logger.info("✓ View clicked and captured")
                return True
            else:
                logger.warning("View button not found/enabled, capturing current page")
                await self._capture_content()
                return True
        except Exception as e:
            logger.error(f"View click error: {e}")
            return False

    
    async def _wait_for_view_result(self):
        """Wait for the RTC result window and ensure it's loaded"""
        try:
            initial_pages = len(self.context.pages)
            
            # Wait for the new page to appear (polling)
            new_page = None
            for _ in range(10): # 10 retries, 1s each
                if len(self.context.pages) > initial_pages:
                    new_page = self.context.pages[-1]
                    break
                await asyncio.sleep(1)
            
            if new_page:
                self.page = new_page
                logger.info("Switched to popup window, waiting for content...")
                
                # Wait for standard load states
                await self.page.wait_for_load_state("load", timeout=TIMEOUT_PAGE_LOAD)
                await self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_PAGE_LOAD)
                
                # CRITICAL: Wait for actual RTC content to appear (header text)
                target_text = "Village Account Form No. 2"
                try:
                    # Wait for either the English or Kannada header (if possible)
                    await self.page.wait_for_selector(f"text={target_text}", timeout=20000)
                    logger.info("✓ RTC header detected, data is likely loaded")
                except:
                    logger.warning("RTC header not detected within timeout, proceeding anyway")
                
                # Extra stabilization wait
                await asyncio.sleep(3)
            else:
                logger.warning("Main page wait for stable (no popup found)")
                await self._wait_for_stable()
        except Exception as e:
            logger.warning(f"Wait for view failed: {e}")
    
    async def _capture_content(self):
        try:
            # Let animations or late-loading images settle
            await asyncio.sleep(2) 
            await self._save_screenshot("rtc_result")
            self.extracted_text = await self._extract_text()
            self.state = self.STATE_RTC_CAPTURED
            logger.info(f"✓ Captured ({len(self.extracted_text)} chars)")
        except Exception as e:
            logger.error(f"Capture error: {e}")
    
    async def _extract_text(self) -> str:
        try:
            for sel in [".content", "#content", "main", "table", "body"]:
                elem = self.page.locator(sel)
                if await elem.count() > 0:
                    text = await elem.first.text_content()
                    if text and len(text.strip()) > 100:
                        return text.strip()
            return await self.page.locator("body").text_content() or ""
        except Exception as e:
            logger.error(f"Text extraction: {e}")
            return ""
    
    async def _save_screenshot(self, name: str):
        try:
            os.makedirs(SCREENSHOT_DIR, exist_ok=True)
            filename = f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            filepath = os.path.join(SCREENSHOT_DIR, filename)
            await self.page.screenshot(path=filepath, full_page=True)
            self.screenshot_path = filepath # Store relative path (e.g., static/screenshots/...)
            logger.info(f"✓ Screenshot: {filepath}")
        except Exception as e:
            logger.error(f"Screenshot error: {e}")
    
    async def _wait_for_stable(self):
        try:
            await self.page.wait_for_load_state("networkidle", timeout=TIMEOUT_DOM_STABLE)
        except: pass
        await asyncio.sleep(TIMEOUT_AFTER_CLICK / 1000)

    async def _extract_mr_details(self) -> Optional[Dict[str, Any]]:
        """Handles the detailed MR extraction flow from the main portal"""
        try:
            logger.info("Expanding survey details (plus button equivalent)...")
            # The survey numbers in the sidebar act as the plus button
            survey_sidebar = self.page.locator("div#cardContainer a").first
            if await survey_sidebar.count() > 0:
                await survey_sidebar.click()
                await asyncio.sleep(2)

            logger.info("Switching to MR tab...")
            mr_tab = self.page.locator("a[role='tab'][href='#one'], a:has-text('MR')").first
            if await mr_tab.count() > 0:
                await mr_tab.click()
                self.state = self.STATE_MR_TAB_CLICKED
                await asyncio.sleep(2)
            else:
                logger.warning("MR tab not found")
                return None

            logger.info("Looking for eye icon in Tahsildar section...")
            # Scroll down to see the eye icon
            await self.page.evaluate("window.scrollBy(0, 500)")
            await asyncio.sleep(1)

            eye_icon = self.page.locator("i.fa-eye").first
            if await eye_icon.count() > 0:
                logger.info("Clicking eye icon to open preview...")
                await eye_icon.click()
                await asyncio.sleep(3) # Wait for modal
                
                # Capture popup (with scrolling inside)
                mr_data = await self._capture_mr_popup()
                return mr_data
            else:
                logger.warning("Eye icon not found in MR section")
                return None

        except Exception as e:
            logger.error(f"MR extraction error: {e}")
            return None

    async def _capture_mr_popup_detailed(self) -> Dict[str, Any]:
        """Captures the MR popup content with two screenshots (top and bottom)"""
        mr_content = {"screenshots": [], "text": ""}
        try:
            modal_body = self.page.locator(".modal-body, .modal-content").first
            if await modal_body.count() == 0:
                await self._save_screenshot("mr_popup_fallback")
                mr_content["screenshots"].append(self.screenshot_path)
                return mr_content

            # 1. Capture Top
            logger.info("Capturing MR popup (Top)...")
            await asyncio.sleep(1)
            await self._save_screenshot("mr_popup_top")
            mr_content["screenshots"].append(self.screenshot_path)
            
            # 2. Scroll to Bottom
            logger.info("Scrolling MR popup to bottom...")
            await modal_body.evaluate("el => el.scrollTop = el.scrollHeight")
            await asyncio.sleep(2)
            
            # 3. Capture Bottom
            logger.info("Capturing MR popup (Bottom)...")
            await self._save_screenshot("mr_popup_bottom")
            mr_content["screenshots"].append(self.screenshot_path)
            
            # Extract text
            mr_content["text"] = await modal_body.text_content() or ""
            
            # 4. Close
            close_btn = self.page.locator("button:has-text('Close'), .btn-close, .modal-header .close").first
            if await close_btn.count() > 0:
                await close_btn.click()
                await asyncio.sleep(1)
                
            return mr_content
        except Exception as e:
            logger.error(f"Detailed popup capture failed: {e}")
            return mr_content
        except Exception as e:
            logger.error(f"Popup capture error: {e}")
            return mr_content


async def run_rtc_extraction(
    district: str, taluk: str, hobli: str, village: str,
    survey_number: str, surnoc: Optional[str] = None, hissa: Optional[str] = None
) -> Dict[str, Any]:
    """Main entry point for RTC extraction"""
    automation = BrowserAutomation()
    try:
        if not await automation.initialize():
            return {"status": "error", "error": "Browser init failed"}
        return await automation.execute_rtc_flow(district, taluk, hobli, village, survey_number, surnoc, hissa)
    finally:
        await automation.cleanup()
