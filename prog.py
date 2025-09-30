import os
import time
from dotenv import load_dotenv
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from twocaptcha import TwoCaptcha

load_dotenv()
TWOCAPTCHA_API_KEY = os.getenv("TWOCAPTCHA_API_KEY")
TEST_EMAIL = os.getenv("EMAIL")
TEST_PASS = os.getenv("PASS")

def test_discord_captcha(email: str, password: str) -> dict:
    driver = None
    try:
        # undetected-chromedriver
        options = uc.ChromeOptions()
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36")

        driver = uc.Chrome(options=options)
        driver.get("https://discord.com/login")

        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.NAME, "email"))
        )

        driver.find_element(By.NAME, "email").send_keys(email)
        driver.find_element(By.NAME, "password").send_keys(password)
        driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

        try:
            iframe = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "iframe[src*='hcaptcha.com']"))
            )

            iframe_src = iframe.get_attribute("src")
            print("iframe src:", iframe_src)

            import urllib.parse as urlparse
            from urllib.parse import parse_qs

            parsed = urlparse.urlparse(iframe_src)
            
            site_key = None
            for part in (parsed.query, parsed.fragment):
                if part:
                    qs = parse_qs(part)
                    if "sitekey" in qs:
                        site_key = qs["sitekey"][0]
                        break
                    
            if not site_key:
                return {"status": "error", "message": f"cant enter in iframe src: {iframe_src}"}


            print(f"CAPTCHA!, sitekey={site_key}, 2captha working...")

            solver = TwoCaptcha(TWOCAPTCHA_API_KEY)
            result = solver.hcaptcha(sitekey=site_key, url=driver.current_url)
            captcha_code = result["code"]

            driver.execute_script(
                "document.querySelector(\"textarea[name='h-captcha-response']\").value = arguments[0];",
                captcha_code,
            )

            driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

            # waiting for login
            try:
                WebDriverWait(driver, 15).until(EC.url_contains("channels"))
                return {"status": "success", "message": "login!"}
            except TimeoutException:
                return {"status": "failed", "message": "cant login :("}


        except TimeoutException:
            # no captcha
            try:
                WebDriverWait(driver, 15).until(EC.url_contains("channels"))
                return {"status": "success", "message": "no captha login sucsesful"}
            except TimeoutException:
                return {"status": "failed", "message": "no captha cant login"}

    except Exception as e:
        return {"status": "error", "message": f"err: {str(e)}"}
    finally:
        if driver:
            time.sleep(3)
            driver.quit()


if __name__ == "__main__":
    test_email = TEST_EMAIL
    test_password = TEST_PASS

    result = test_discord_captcha(test_email, test_password)
    print(f"Result: {result['status']}")
    print(f"Message: {result['message']}")

