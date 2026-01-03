from fastapi import FastAPI
from fastapi.responses import JSONResponse
from models import UserDetails
from validation import PanAadharValidator
import uvicorn
import logging
import asyncio

logger = logging.getLogger(__name__)

app = FastAPI()

validator = PanAadharValidator()

@app.post("/pan-aadhaar/validate", response_class=JSONResponse)
async def validate_user_details(user_details: UserDetails):

    try:

        pan = user_details.PanNumber
        pan = pan.strip().upper()
        aadhaar = user_details.AadhaarNumber

        result = await validator.run_validation(pan, aadhaar)

        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Error in validate_user_details endpoint: {str(e)}")
        return JSONResponse(content={"error": "Internal Server Error"}, status_code=500)


async def main():
    logger.info("Starting FastAPI server...")
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

if __name__ == "__main__":
    asyncio.run(main())



