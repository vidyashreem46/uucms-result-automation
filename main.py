from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import pandas as pd
import time, os

options = Options()
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1920,1080")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
wait = WebDriverWait(driver, 15)

def login(driver, wait, username, password, max_attempts=5):
    for attempt in range(1, max_attempts + 1):
        print(f"  Login attempt {attempt}...")
        driver.get("https://uucms.karnataka.gov.in/Login/Index")
        time.sleep(3)
        captcha_field = wait.until(EC.presence_of_element_located((By.ID, "Generatedcaptcha")))
        captcha_value = captcha_field.get_attribute("value")
        captcha_clean = captcha_value.replace(" ", "").strip()
        print(f"    CAPTCHA: '{captcha_value}' → clean: '{captcha_clean}'")
        if not captcha_clean:
            print("    ⚠️ Empty CAPTCHA, retrying...")
            continue
        driver.find_element(By.ID, "txtUserName").clear()
        driver.find_element(By.ID, "txtUserName").send_keys(username)
        driver.find_element(By.ID, "txtPassword").clear()
        driver.find_element(By.ID, "txtPassword").send_keys(password)
        driver.find_element(By.ID, "Input_captcha").clear()
        driver.find_element(By.ID, "Input_captcha").send_keys(captcha_clean)
        driver.execute_script("document.getElementById('HiddenUserName').value = arguments[0]", username)
        driver.execute_script("document.getElementById('HiddenPassword').value = arguments[0]", password)
        driver.execute_script("document.getElementById('HiddenInputCaptcha').value = arguments[0]", captcha_clean)
        driver.execute_script("document.getElementById('HiddenGeneratedCaptcha').value = arguments[0]", captcha_value)
        wait.until(EC.element_to_be_clickable((By.ID, "Submit"))).click()
        time.sleep(3)
        if "Success" in driver.current_url:
            print(f"    ✅ Logged in!")
            return True
        print(f"    ❌ Failed, retrying...")
    return False

try:
    USERNAME = "Your Name"
    PASSWORD = "password"

    # ── STEP 1: Login ─────────────────────────────────────────────────────
    print("Step 1: Logging in...")
    if not login(driver, wait, USERNAME, PASSWORD):
        raise Exception("Login failed after multiple attempts.")

    # ── STEP 2: Exam Applications ─────────────────────────────────────────
    print("\nStep 2: Navigating to Exam Applications...")
    driver.get("https://uucms.karnataka.gov.in/ExamGeneral/ExamApplications")
    time.sleep(3)
    print(f"  ✅ URL: {driver.current_url}")

    # ── STEP 3: Click View Result on last row (Term III) ──────────────────
    print("\nStep 3: Clicking View Result on last row (Term III)...")
    view_result_links = wait.until(EC.presence_of_all_elements_located(
        (By.XPATH, "//a[normalize-space()='View Result']")
    ))
    print(f"  Found {len(view_result_links)} View Result links")
    last_link = view_result_links[-1]
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", last_link)
    time.sleep(1)
    driver.execute_script("arguments[0].click();", last_link)
    time.sleep(3)
    print(f"  ✅ Result page URL: {driver.current_url}")

    # ── STEP 4: Click the View button ─────────────────────────────────────
    print("\nStep 4: Clicking View button...")
    view_btn = wait.until(EC.presence_of_element_located(
        (By.XPATH, "//button[normalize-space()='View'] | //input[@value='View'] | //a[normalize-space()='View']")
    ))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", view_btn)
    time.sleep(1)
    driver.execute_script("arguments[0].click();", view_btn)
    time.sleep(3)
    print("  ✅ View clicked!")

    # ── STEP 5: Scrape marks table into pandas ────────────────────────────
    print("\nStep 5: Extracting marks table...")
    from io import StringIO
    tables = pd.read_html(StringIO(driver.page_source))
    print(f"  Found {len(tables)} table(s)")

    df = max(tables, key=lambda t: len(t))

    # Drop the last row (contains SGPA/CGPA summary text, not data)
    df = df[:-1].reset_index(drop=True)

    # Drop Letter Grade column if all NaN
    df = df.dropna(axis=1, how='all')

    print("\n── Marks Table ───────────────────────────────")
    print(df.to_string(index=False))

    # ── STEP 6: Save to Downloads ─────────────────────────────────────────
    excel_path = r"Excel file Location"
    csv_path   = r"Csv file Location"
    df.to_excel(excel_path, index=False)
    df.to_csv(csv_path, index=False)
    print(f"\n  ✅ Excel saved → {excel_path}")
    print(f"  ✅ CSV saved   → {csv_path}")

    time.sleep(3)

finally:
    driver.quit()
