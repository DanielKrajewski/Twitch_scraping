import os
import time
import shutil
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


# 📁 Gdzie zapisujemy czaty
BASE_DOWNLOAD_DIR = os.path.abspath("downloaded_chats")

# 🔧 Chrome z automatycznym pobieraniem
chrome_options = webdriver.ChromeOptions()
prefs = {
    "download.prompt_for_download": False,
    "download.default_directory": BASE_DOWNLOAD_DIR,
    "safebrowsing.enabled": True
}
chrome_options.add_experimental_option("prefs", prefs)
chrome_options.add_argument("--start-maximized")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

def wait_for_download(folder, timeout=60):
    end_time = time.time() + timeout
    while time.time() < end_time:
        for f in os.listdir(folder):
            if f.endswith(".csv") and not f.endswith(".crdownload"):
                return f
        time.sleep(1)
    return None

def download_chat(category, streamer, url):
    video_id = url.split("/")[-1]
    file_name = f"{streamer}_{video_id}.csv"
    target_folder = os.path.join(BASE_DOWNLOAD_DIR, category)
    os.makedirs(target_folder, exist_ok=True)
    target_path = os.path.join(target_folder, file_name)

    if os.path.exists(target_path):
        print(f"✔️ Plik już istnieje, pomijam: {target_path}")
        return

    driver.get("https://www.twitchchatdownloader.com/")

    input_field = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "video-url"))
    )
    input_field.clear()
    input_field.send_keys(url)

    download_button = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, "//button[@title='Download chat']"))
    )
    download_button.click()
    
    #check if there is no error : <p class="m-0">Error: This video has expired and is no longer available.</p>
    try:
        error_message = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//p[contains(text(), 'Error:')]"))
        )
        if error_message:
            print(f"❌ Błąd: {error_message.text}")
            #delete this url from the file and go next
            with open("vod_links.txt", "r", encoding="utf-8") as f:
                lines = f.readlines()
            with open("vod_links.txt", "w", encoding="utf-8") as f:
                for line in lines:
                    if url not in line:
                        f.write(line)
            return
    except:
        pass

    # Czekamy aż przycisk eksportu stanie się aktywny 
    # <button type="button" title="Export chat" class="btn btn-primary text-nowrap rounded w-100"><svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" viewBox="0 0 16 16" class="bootstrap-svg-icon me-2"><path fill-rule="evenodd" d="M14 4.5V14a2 2 0 0 1-2 2h-1v-1h1a1 1 0 0 0 1-1V4.5h-2A1.5 1.5 0 0 1 9.5 3V1H4a1 1 0 0 0-1 1v9H2V2a2 2 0 0 1 2-2h5.5L14 4.5ZM3.517 14.841a1.13 1.13 0 0 0 .401.823c.13.108.289.192.478.252.19.061.411.091.665.091.338 0 .624-.053.859-.158.236-.105.416-.252.539-.44.125-.189.187-.408.187-.656 0-.224-.045-.41-.134-.56a1.001 1.001 0 0 0-.375-.357 2.027 2.027 0 0 0-.566-.21l-.621-.144a.97.97 0 0 1-.404-.176.37.37 0 0 1-.144-.299c0-.156.062-.284.185-.384.125-.101.296-.152.512-.152.143 0 .266.023.37.068a.624.624 0 0 1 .246.181.56.56 0 0 1 .12.258h.75a1.092 1.092 0 0 0-.2-.566 1.21 1.21 0 0 0-.5-.41 1.813 1.813 0 0 0-.78-.152c-.293 0-.551.05-.776.15-.225.099-.4.24-.527.421-.127.182-.19.395-.19.639 0 .201.04.376.122.524.082.149.2.27.352.367.152.095.332.167.539.213l.618.144c.207.049.361.113.463.193a.387.387 0 0 1 .152.326.505.505 0 0 1-.085.29.559.559 0 0 1-.255.193c-.111.047-.249.07-.413.07-.117 0-.223-.013-.32-.04a.838.838 0 0 1-.248-.115.578.578 0 0 1-.255-.384h-.765ZM.806 13.693c0-.248.034-.46.102-.633a.868.868 0 0 1 .302-.399.814.814 0 0 1 .475-.137c.15 0 .283.032.398.097a.7.7 0 0 1 .272.26.85.85 0 0 1 .12.381h.765v-.072a1.33 1.33 0 0 0-.466-.964 1.441 1.441 0 0 0-.489-.272 1.838 1.838 0 0 0-.606-.097c-.356 0-.66.074-.911.223-.25.148-.44.359-.572.632-.13.274-.196.6-.196.979v.498c0 .379.064.704.193.976.131.271.322.48.572.626.25.145.554.217.914.217.293 0 .554-.055.785-.164.23-.11.414-.26.55-.454a1.27 1.27 0 0 0 .226-.674v-.076h-.764a.799.799 0 0 1-.118.363.7.7 0 0 1-.272.25.874.874 0 0 1-.401.087.845.845 0 0 1-.478-.132.833.833 0 0 1-.299-.392 1.699 1.699 0 0 1-.102-.627v-.495Zm8.239 2.238h-.953l-1.338-3.999h.917l.896 3.138h.038l.888-3.138h.879l-1.327 4Z"></path></svg>Export chat</button>
    # so wait until it is not disabled
    button = WebDriverWait(driver, 3600).until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Export chat')]")))
    button.click()
    time.sleep(2)



    downloaded_file = wait_for_download(BASE_DOWNLOAD_DIR)

    if downloaded_file:
        shutil.move(os.path.join(BASE_DOWNLOAD_DIR, downloaded_file), target_path)
        print(f"💾 Zapisano: {target_path}")
    else:
        print(f"❌ Nie udało się pobrać dla: {url}")

# 📥 Wczytywanie linków
with open("vod_links.txt", "r", encoding="utf-8") as f:
    lines = f.readlines()

# Pomijamy pierwszą linię (nagłówek) i przetwarzamy resztę
for line in lines[1:]:
    parts = line.strip().split("\t")
    if len(parts) >= 5:
        category = parts[0].strip().replace(" ", "_")
        streamer = parts[1].strip().replace(" ", "_")
        vod_url = parts[4].strip()
        try:
            download_chat(category, streamer, vod_url)
        except Exception as e:
            print(f"❗ Błąd przy {vod_url}: {e}")
            continue

driver.quit()
