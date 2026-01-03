import json
import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from typing import List, Dict, Union
import logging

logger = logging.getLogger(__name__)


URL = "https://eportal.incometax.gov.in/iec/foservices/#/pre-login/link-aadhaar-status"


class PanAadharValidator:

    def __init__(self, url: str = URL):
        self.url = url

    async def setup_driver(self):
        """
        Docstring for setup_driver
        
        :param self: Description
        """
        try:
                
            chrome_options = Options()
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")
            service = Service(r"C:\chrome_driver\chromedriver-win64\chromedriver.exe")
            driver = webdriver.Chrome(
                service=service,
                options=chrome_options
            )
            wait = WebDriverWait(driver, 25)
            return driver, wait
        except Exception as e:
            logger.error(f"Error setting up WebDriver: {str(e)}")
            raise
    
    async def enter_pan_aadhaar(self, driver, wait, pan, aadhaar):
        """
        Docstring for enter_pan_aadhaar
        
        :param self: Description
        :param driver: Description
        :param wait: Description
        :param pan: Description
        :param aadhaar: Description
        """

        try:

            driver.get(self.url)

            pan_input = wait.until(
                EC.visibility_of_element_located((By.XPATH, "//input[@id='mat-input-0']"))
            )
            pan_input.clear()
            pan_input.send_keys(pan)

            time.sleep(0.5)

            aadhaar_input = wait.until(
                EC.visibility_of_element_located((By.XPATH, "//input[@id='mat-input-1']"))
            )
            aadhaar_input.clear()
            aadhaar_input.send_keys(aadhaar)

            time.sleep(0.5)

            view_btn = wait.until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[@aria-label='View Link Aadhaar Status']")
                )
            )
            view_btn.click()
        except Exception as e:
            logger.error(f"Error entering PAN and Aadhaar: {str(e)}")
            raise

    
    async def get_popup_text(self, wait):
        """
        Docstring for get_popup_text
        
        :param self: Description
        :param wait: Description
        """

        try:
            modal_body = wait.until(
            EC.visibility_of_element_located((By.ID, "linkAadhaarFailure_desc"))
            )
            text = modal_body.find_element(By.TAG_NAME, "span").text
            return text
        except Exception as e:
            logger.error(f"Error getting popup text: {str(e)}")
            raise

    async def close_popup(self, wait):
        """
        Docstring for close_popup
        
        :param self: Description
        :param wait: Description
        """

        try:

            close_btn = wait.until(
                EC.element_to_be_clickable((By.ID, "linkAadhaarFailureClose"))
            )
            close_btn.click()
        except Exception as e:  
            logger.error(f"Error closing popup: {str(e)}")
            raise

    async def get_status_from_text(self, popup_text: str, retry_records: list, pan: str, aadhaar:str) -> Union[bool, str]:

        """
        Docstring for get_status_from_text
        
        :param self: Description
        :param popup_text: Description
        :type popup_text: str
        :param retry_records: Description
        :type retry_records: list
        :param pan: Description
        :type pan: str
        :param aadhaar: Description
        :type aadhaar: str
        :return: Description
        :rtype: bool | str
        """

        text = popup_text.lower()

        if "already linked to given aadhaar" in text:
            return "linked"

        elif "pan does not exist" in text:
            return "pan is wrong"

        elif "please enter a valid aadhaar" in text:
            return "aadhaar is wrong"

        elif "linked to some other aadhaar" in text:
            return "linked to other aadhaar"

        elif "exceeded the limit to invoke the service" in text:
            retry_records.append({
                "pan": pan,
                "aadhaar": aadhaar,
                "reason": "rate limit exceeded"
            })
            return "retry"

        else:
            return False
        
    async def run_validation(self, pan: str, aadhaar: str):

        """
        Docstring for run_validation
        
        :param self: Description
        :param pan: Description
        :type pan: str
        :param aadhaar: Description
        :type aadhaar: str
        """

        try: 

            driver, wait = await self.setup_driver()

            results = []
            retry_records = []
            record = {
                "pan": pan,
                "aadhaar": aadhaar
            }
            try:

                await self.enter_pan_aadhaar(driver, wait, pan, aadhaar)

                popup_text = await self.get_popup_text(wait)
                print(f"[{pan}] POPUP:", popup_text)

                status = await self.get_status_from_text(popup_text, retry_records, pan, aadhaar)

                await self.close_popup(wait)

            except Exception as e:
                logger.error(f"Error processing PAN: {pan}, Aadhaar: {aadhaar} - {str(e)}")
                status = False

            time.sleep(2)

            record["status"] = status
            results.append(record)

            # Initialize with default values
            json_result = results
            json_retry_records = retry_records

            # Read existing results and append
            try:
                with open("output.json", "r", encoding="utf-8") as f:
                    existing_results = json.load(f)
                    if isinstance(existing_results, list):
                        existing_results.extend(results)
                        json_result = existing_results
            except (FileNotFoundError, json.JSONDecodeError):
                pass

            # Read existing retry records and append
            try:
                with open("retry.json", "r", encoding="utf-8") as f:
                    existing_retry = json.load(f)
                    if isinstance(existing_retry, list):
                        existing_retry.extend(retry_records)
                        json_retry_records = existing_retry
            except (FileNotFoundError, json.JSONDecodeError):
                pass

            with open("output.json", "w", encoding="utf-8") as f:
                json.dump(json_result, f, indent=4, ensure_ascii=False)

            with open("retry.json", "w", encoding="utf-8") as f:
                json.dump(json_retry_records, f, indent=4, ensure_ascii=False)

            driver.quit()
            print("✅ Process completed")
            
            # Improved status logic
            response = {
                "event": "validation"
            }
            
            if status == "retry":
                response["status"] = False
                response["result"] = retry_records
            
            elif status == "linked to other aadhaar":
                response["status"] = True
                response["result"] = results
                
            elif status == "aadhaar is wrong":
                response["status"] = False
                response["result"] = results
                
            elif status == "linked":
                response["status"] = True
                response["result"] = results
                
            elif status == "pan is wrong":
                response["status"] = False
                response["result"] = results
                
            else:  # status == False (internal error)
                response["status"] = "internal server error"
                response["result"] = results
            
            return response

        except Exception as e:
            logger.error(f"Unexpected error during validation: {str(e)}")
            return {
                "event": "validation",
                "status": "internal server error",
                "result": ["error"]
            }