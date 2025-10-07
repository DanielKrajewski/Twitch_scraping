from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import undetected_chromedriver as uc
import time
from datetime import datetime, timedelta
import os

def load_config(file_path):
    config = {}
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue  # pomijamy puste linie i komentarze
            if '=' in line:
                key, value = line.split('=', 1)
                key = key.strip()
                value = value.strip()
                
                # Jeśli wartość zawiera przecinek, traktuj jako listę
                if ',' in value:
                    config[key] = [item.strip() for item in value.split(',')]
                # Jeśli to liczba, konwertuj na int
                elif value.isdigit():
                    config[key] = int(value)
                else:
                    config[key] = value
    return config

# Użycie
config = load_config('config.txt')

SCROLLS = config.get('SCROLLS', 10)
CATEGORIES_NUMBER = config.get('CATEGORIES_NUMBER', 15)
VODS_PER_CATEGORY = config.get('VODS_PER_CATEGORY', 50)
CATEGORIES_TO_OMMIT = config.get('CATEGORIES_TO_OMMIT', ['just chatting'])
MIN_VIEWS = config.get('MIN_VIEWS', 10000)
MIN_LENGTH = config.get('MIN_LENGTH', 3600)
MAX_LENGTH = config.get('MAX_LENGTH', 28800)

# Konfiguracja przeglądarki
options = Options()
options.add_argument("--start-maximized")

driver = uc.Chrome(options=options,headless=False)
wait = WebDriverWait(driver, 15)

def parse_duration(duration_str):
    parts = duration_str.split(':')
    parts = [int(p.replace('h','').replace('m','').replace('s','')) for p in parts]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    elif len(parts) == 2:
        return parts[0] * 60 + parts[1]
    elif len(parts) == 1:
        return parts[0]
    return 0

def parse_date(opis: str) -> str:
    dzisiaj = datetime.now()
    
    if opis == "wczoraj":
        data = dzisiaj - timedelta(days=1)
    elif opis == "przedwczoraj":
        data = dzisiaj - timedelta(days=2)
    elif "dni temu" in opis:
        dni = int(opis.split()[0])
        data = dzisiaj - timedelta(days=dni)
    elif "godzin temu" in opis:
        godzin = int(opis.split()[0])
        dni = godzin // 24
        data = dzisiaj - timedelta(days=dni)
    else:
        return "Nieznany format danych"
    
    return data.strftime("%d.%m.%Y")

def parse_views(views_str: str) -> int:
    # Usuń "wyświetleń/wyświetlenia" i zbędne spacje
    clean_str = views_str.replace("wyświetleń", "").replace("wyświetlenia", "").strip()
    
    # Podziel na liczbę i jednostkę
    if "mln" in clean_str:
        num_str = clean_str.replace("mln", "").strip().replace(",", ".")
        multiplier = 1_000_000
    elif "tys." in clean_str:
        num_str = clean_str.replace("tys.", "").strip().replace(",", ".")
        multiplier = 1_000
    else:
        raise ValueError("Nieznana jednostka w liczbie wyświetleń")
    
    # Zamień na float i pomnóż
    num_float = float(num_str)
    return int(num_float * multiplier)

# 1. Wejdź na stronę kategorii
driver.get("https://www.twitch.tv/directory?sort=VIEWER_COUNT")

time.sleep(2)

# 3. Zbierz najpopularniejsze kategorie po tytule (CoreText-sc-1txzju1-0 gLOyjL)
categories = driver.find_elements(By.XPATH, '//h2[contains(@class,"CoreText-sc-1txzju1-0 gLOyjL")]')[:CATEGORIES_NUMBER]
category_links = []
for category in categories:
    try:
        link = category.find_element(By.XPATH, '..').get_attribute('href')
        category_links.append(link)
    except Exception as e:
        print(f"⚠️ Nie udało się znaleźć linku do kategorii: {e}")
print(f"✅ Zebrano {len(category_links)} kategorie: {category_links}")
vods_data = []
category_links = [link for link in category_links if link.split("/")[-1] not in CATEGORIES_TO_OMMIT]
# 4. Iteruj po kategoriach
for category_url in category_links:
    vods_category = []
    driver.get(category_url)
    category_name = category_url.split("/")[-1]
    time.sleep(2)

    # 5. Kliknij "Filmy"
    try:
        movies_tab = wait.until(EC.element_to_be_clickable((By.XPATH, '//div[contains(@class,"ScTitle") and text()="Filmy"]')))
        movies_tab.click()
        print(f"➡️ Przechodzę do filmów w kategorii {category_name}")
    except:
        print(f"⚠️ Nie znaleziono zakładki Filmy dla {category_name}")
        continue

    time.sleep(2)

    # 6. Filtruj po języku: English wystarczy tylko raz filtr dla wszystkich kategorii
    if category_name == category_links[0].split("/")[-1]:  # tylko dla pierwszej kategorii
        try:
            lang_filter = wait.until(EC.element_to_be_clickable((By.XPATH, '//div[@data-a-target="tw-core-button-label-text" and contains(text(), "Język")]')))
            lang_filter.click()
            time.sleep(1)
            english_option = wait.until(EC.element_to_be_clickable((By.XPATH, '//div[text()="English"]')))
            english_option.click()
            print("✅ Zaznaczono filtr językowy: English")
        except:
            print("⚠️ Nie udało się zaznaczyć języka English")
        time.sleep(2)
        try:
            sort_button = wait.until(EC.element_to_be_clickable((By.XPATH, '//div[@data-a-target="tw-core-button-label-text" and contains(text(), "Liczba wyświetleń")]')))
            sort_button.click()
            print("✅ Posortowano po liczbie wyświetleń")
        except:
            print("⚠️ Nie udało się posortować filmów")

    time.sleep(2)


    
    # 8. Zbierz VOD-y - class="ScCoreLink-sc-16kq0mq-0 hcWFnG InjectLayout-sc-1i43xsx-0 erbweM tw-link"
    for i in range(SCROLLS):
        #jeśli nie ma więcej VOD-ów to nie scrolluj
        try:
            vod_elements = driver.find_elements(By.XPATH, '//a[@data-a-target="preview-card-image-link"]')
            if len(vod_elements) == 0:
                print("⚠️ Nie znaleziono VOD-ów do zebrania")
                break
        except:
            print("⚠️ Nie znaleziono VOD-ów do zebrania")
            break
        driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'end'});", vod_elements[-1])
        time.sleep(2)
    
    print(f"➡️ Zbieram VOD-y z kategorii {category_name}")
    print(f"➡️ Zebrano {len(vod_elements)} VOD-ów")
    #odsiej VOD-y, które mają mniej niż 1h i więcej niż 8h czas w <div class="ScMediaCardStatWrapper-sc-anph5i-0 jRUNHm tw-media-card-stat">6:36:46</div>
    # zbierz VOD-y, które mają czas od 1h do 8h
    
    for vod in vod_elements:
        try:
            link = vod.get_attribute('href')
            article = vod.find_element(By.XPATH, "./ancestor::article")
            #teraz w article znajdź class="Layout-sc-1xcs6mc-0 cVmNmw">KaiCenat</div>
            channel_name = article.find_element(By.XPATH, './/div[contains(@class,"Layout-sc-1xcs6mc-0 cVmNmw")]').text

            duration = article.find_element(By.XPATH, ".//div[contains(@class, 'ScPositionCorner-sc-1shjvnv-1')][1]//div[contains(@class, 'tw-media-card-stat')]").text
            views = article.find_element(By.XPATH, ".//div[contains(@class, 'ScPositionCorner-sc-1shjvnv-1')][2]//div[contains(@class, 'tw-media-card-stat')]").text
            views = parse_views(views)
            date = article.find_element(By.XPATH, ".//div[contains(@class, 'ScPositionCorner-sc-1shjvnv-1')][3]//div[contains(@class, 'tw-media-card-stat')]").text
            date = parse_date(date)
            seconds = parse_duration(duration)
            name = article.find_element(By.XPATH, './/h3[contains(@class,"CoreText-sc-1txzju1-0 kBMZbI")]').text
            if MIN_LENGTH <= seconds <= MAX_LENGTH & views >= MIN_VIEWS:
                vods_category.append((category_name, channel_name,name,date,link, seconds,views))
        except:
            continue
    #weź pierwsze X VOD-ów

    vods_category = vods_category[:VODS_PER_CATEGORY]
    vods_data.extend(vods_category)
    print(f"✅ Zebrano {len(vods_category)} VOD-ów z kategorii {category_name}")


# 9. zapisz do pliku
# Nagłówek (tylko dla nowego pliku)
HEADER = "Category\tChannel\tTitle\tDate\tLink\tDuration\tViews\n"

# Sprawdź, czy plik istnieje i czy ma zawartość
file_exists = os.path.exists("vod_links.txt") and os.path.getsize("vod_links.txt") > 0

# Otwórz plik w trybie dopisywania (lub utwórz nowy)
with open("vod_links.txt", "a+", encoding="utf-8") as f:
    # Jeśli plik jest nowy/pusty, dodaj nagłówek
    if not file_exists:
        f.write(HEADER)
    
    # Przesuń kursor na początek, aby odczytać istniejące linki
    f.seek(0)
    existing_links = set()
    next(f)  # Pomijamy nagłówek (jeśli istnieje)
    for line in f:
        parts = line.strip().split("\t")
        if len(parts) >= 5:  # Zakładamy, że link jest w kolumnie 4 (indeks 4)
            existing_links.add(parts[4])  # Zbieramy unikalne linki
    
    # Dopisz tylko nowe rekordy
    for cat, chal, na, dat, link, dur, v in vods_data:
        if link not in existing_links:
            f.write(f"{cat}\t{chal}\t{na}\t{dat}\t{link}\t{dur}\t{v}\n")

print(f"\n✅ Zapisano {len(vods_data)} VODów do pliku 'vod_links.txt'")
driver.quit()
