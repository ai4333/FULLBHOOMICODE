import asyncio
import logging
from automation import BrowserAutomation

async def test_search():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    automation = BrowserAutomation()
    try:
        if not await automation.initialize():
            return {"status": "error", "error": "Failed to initialize browser"}
        
        result = await automation.execute_rtc_flow(
            "Mysore", "K.R.Nagar", "HOSAGRAHARA", "MANCHANAHALLI", "507", "*", "*"
        )
        
        logger.info(f"Result: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Error: {e}")
        return {"status": "error", "error": str(e)}
    finally:
        await automation.cleanup()

if __name__ == "__main__":
    asyncio.run(test_search())