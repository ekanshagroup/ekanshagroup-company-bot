import time
import re
import random
import gspread
from oauth2client.service_account import ServiceAccountCredentials

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# GOOGLE SHEETS
scope = ["https://spreadsheets.google.com/feeds",
         "https://www.googleapis.com/auth/drive"]

creds = ServiceAccountCredentials.from_json_keyfile_name("credentials.json", scope)
client = gspread.authorize(creds)

sheet = client.open("Company Details").sheet1
companies = sheet.col_values(1)

# SELENIUM SETUP
options = Options()
options.add_argument("--headless")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

def format_name(name):
    return " ".join([w.capitalize() for w in name.split()])

def get_website(email):
    if not email:
        return ""
    domain = email.split("@")[-1]
    if any(x in domain for x in ["gmail", "yahoo", "hotmail", "outlook"]):
        return ""
    return "www." + domain

def extract(company):
    try:
        driver.get("https://www.zaubacorp.com")

        search = driver.find_element(By.NAME, "search")
        search.clear()
        search.send_keys(company)
        search.send_keys(Keys.RETURN)

        time.sleep(5)

        try:
            driver.find_element(By.XPATH, "//a[contains(@href,'/company')]").click()
        except:
            return ["Not Found"]*9

        time.sleep(5)

        text = driver.find_element(By.TAG_NAME, "body").text

        cin = re.search(r"CIN\s*[:\-]?\s*([A-Z0-9]+)", text)
        cin = cin.group(1) if cin else ""

        email_match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
        email = email_match.group(0) if email_match else ""

        website = get_website(email)

        directors = []
        rows = driver.find_elements(By.XPATH, "//table//tr")
        for r in rows:
            if "Director" in r.text:
                words = r.text.split()
                name = " ".join(words[-2:])
                directors.append(format_name(name))

        directors = ", ".join(set(directors))

        addr = re.search(r"Registered Address(.*?)Email", text, re.DOTALL)
        address = addr.group(1).strip() if addr else ""

        pin_match = re.search(r"\b\d{6}\b", address)
        pin = pin_match.group(0) if pin_match else ""

        states = ["Maharashtra","Gujarat","Delhi","Karnataka","Telangana","Tamil Nadu"]
        state = next((s for s in states if s in address), "")

        city = address.split(",")[-3].strip() if "," in address else ""

        charges = []
        rows = driver.find_elements(By.XPATH, "//table//tr")

        for r in rows:
            cols = r.text.split()
            if len(cols) > 5:
                closure = cols[2]
                amount = cols[-2]

                if closure == "-" or closure == "":
                    charges.append(amount)

        charges = ", ".join(charges)

        return [cin, directors, email, website, city, state, pin, charges, address]

    except Exception as e:
        return ["Error", str(e), "", "", "", "", "", "", ""]

for i, company in enumerate(companies[1:], start=2):
    print("Processing:", company)

    data = extract(company)

    sheet.update(f"B{i}:J{i}", [data])

    time.sleep(random.randint(25, 40))

driver.quit()
