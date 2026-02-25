import time
import os
import threading
import queue
import requests
import urllib3
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# Terminali kirletmemesi için SSL uyarılarını susturuyoruz
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- AYARLAR ---
KAPSAM_DOMAIN = "https://mmf.mehmetakif.edu.tr/tr"
MAX_MOTOR_SAYISI = 1 # 🚀 BOTU İNSAN HIZINA ÇEKTİK (%100 Doğruluk için Tek Motor)

# --- SİSTEM NESNELERİ ---
IS_KUYRUGU = queue.Queue() # Tüm görevlerin ve linklerin toplandığı ana havuz
GORDUKLERIM = set()        # Aynı linki 2 kere kontrol etmemek için geçici hafıza (RAM)

# --- KİLİTLER (İleride motor sayısını artırırsan diye mimariyi koruduk) ---
DOSYA_KILIDI = threading.Lock()
EKRAN_KILIDI = threading.Lock()
SET_KILIDI = threading.Lock()

# --- LİSTELER ---
SABIT_LISTE = [
    "https://mmf.mehmetakif.edu.tr/tr/content/16958/genel-bilgi",
    "https://mmf.mehmetakif.edu.tr/tr/content/16960/misyon-vizyon-temel-degerler",
    "https://mmf.mehmetakif.edu.tr/tr/content/16971/yonetim",
    "https://mmf.mehmetakif.edu.tr/tr/content/16979/idari-personel",
    "https://mmf.mehmetakif.edu.tr/tr/content/16990/koordinatorler",
    "https://mmf.mehmetakif.edu.tr/tr/content/16993/organizasyon-semasi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17444/fakulte-tanitimi",
    "https://mmf.mehmetakif.edu.tr/tr/content/16994/fakultemize-emegi-gecenler",
    "https://mmf.mehmetakif.edu.tr/tr/content/21824/gorev-yapmis-dekanlarimiz",
    "https://mmf.mehmetakif.edu.tr/tr/content/21820/ogrenci-projeleri",
    "https://mmf.mehmetakif.edu.tr/tr/content/17062/akademik-birimler",
    "https://mmf.mehmetakif.edu.tr/tr/content/17066/akademik-personel",
    "https://mehmetakif.edu.tr/tr/content/9060/1/akademik-takvim",
    "https://gs.mehmetakif.edu.tr/form/689/338/usul-ve-esaslar",
    "https://gs.mehmetakif.edu.tr/icerik/1076/338/yoenetmelikler",
    "https://gs.mehmetakif.edu.tr/icerik/1337/338/yoenergeler",
    "https://sksdb.mehmetakif.edu.tr/tr/content/15691/ogrenci-topluluklari-listesi-guncel",
    "https://mmf.mehmetakif.edu.tr/tr/content/20759/projeler",
    "https://mmf.mehmetakif.edu.tr/tr/content/18305/yayinlar",
    "https://mmf.mehmetakif.edu.tr/tr/content/18820/laboratuvarlar",
    "https://mmf.mehmetakif.edu.tr/tr/content/18819/birim-ar-ge-komisyonu",
    "https://mmf.mehmetakif.edu.tr/tr/content/21927/patentler",
    "https://kbys.mehmetakif.edu.tr/",
    "https://mmf.mehmetakif.edu.tr/tr/content/17154/kalite-politikasi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17161/kalite-yonetim-sistemi-dongusu",
    "https://mmf.mehmetakif.edu.tr/tr/content/17162/kalite-guvence-sistemi-puko-dongusu",
    "https://mmf.mehmetakif.edu.tr/tr/content/17205/planlar-ve-raporlar",
    "https://mmf.mehmetakif.edu.tr/tr/content/17156/birim-kalite-komisyonu",
    "https://mmf.mehmetakif.edu.tr/tr/content/17157/birim-kalite-komisyonu-uyelerinin-gorevleri",
    "https://mmf.mehmetakif.edu.tr/tr/content/17159/birim-kalite-komisyon-toplantilari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17164/is-akis-semalari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17166/gorev-tanimlari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17175/koordinatorlukler-ve-komisyonlar",
    "https://mmf.mehmetakif.edu.tr/tr/content/17169/birim-danisma-kurulu-uyeleri",
    "https://mmf.mehmetakif.edu.tr/tr/content/17170/birim-danisma-kurulu-toplanti-tutanaklari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17174/ogrenci-kalite-kurulu-yonergesi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17173/ogrenci-kalite-kurulu-toplantilari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17172/ogrenci-kalite-kurulu-uyeleri",
    "https://mmf.mehmetakif.edu.tr/tr/content/17197/stratejik-amaclar",
    "https://mmf.mehmetakif.edu.tr/tr/content/17198/ic-kalite-guvencesi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17199/anlasmalarimiz",
    "https://mmf.mehmetakif.edu.tr/tr/content/17201/akts",
    "https://mmf.mehmetakif.edu.tr/tr/content/17200/diploma-eki",
    "https://mmf.mehmetakif.edu.tr/tr/content/17202/kalite-yonetim-takvimi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17203/bolum-performans-karne-gostergesi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17204/toplanti-tutanagi-formu",
    "https://kalite.mehmetakif.edu.tr/form/372/620/formlar",
    "https://mmf.mehmetakif.edu.tr/tr/content/17206/is-birligi-protokolleri",
    "https://mmf.mehmetakif.edu.tr/tr/content/17207/faaliyetler-ve-etkinlikler",
    "https://mmf.mehmetakif.edu.tr/tr/content/18941/toplantilar",
    "https://www.yok.gov.tr/",
    "https://yokak.gov.tr/",
    "http://tyyc.yok.gov.tr/",
    "https://www.enqa.eu/",
    "https://www.mudek.org.tr/tr/ana/ilk.shtm",
    "http://www.miak.org/",
    "http://pemder.org.tr/",
    "https://www.taplak.org/",
    "https://mmf.mehmetakif.edu.tr/tr/content/23143/envanter-listesi",
    "https://mmf.mehmetakif.edu.tr/tr/content/23138/kalite-hassas-gorevler-listesi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17111/mmf-yazi-sablonlari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17104/ogrenci-formlari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17100/personel-formlari",
    "https://mmf.mehmetakif.edu.tr/tr/content/17141/ana-sayfa",
    "https://mmf.mehmetakif.edu.tr/tr/content/17138/egitim-ogretim",
    "https://mmf.mehmetakif.edu.tr/tr/content/17137/elektrik-elektronik-muhendisligi",
    "https://mmf.mehmetakif.edu.tr/tr/content/17119/endustri-muhendisligi-",
    "https://mmf.mehmetakif.edu.tr/tr/content/17115/ana-sayfa",
    "https://mmf.mehmetakif.edu.tr/tr/content/8543/iletisim-bilgileri",
    "https://mmf.mehmetakif.edu.tr/tr/content/16970/dekana-yazin"
]

def guvenli_print(mesaj):
    with EKRAN_KILIDI:
        print(mesaj)

def dosyaya_yaz(dosya_adi, mesaj):
    with DOSYA_KILIDI:
        try:
            with open(dosya_adi, "a", encoding="utf-8") as f:
                f.write(mesaj + "\n")
                f.flush()
                os.fsync(f.fileno())
        except: pass

def dosyalari_temizle_ve_konum_goster():
    mevcut_dizin = os.getcwd()
    guvenli_print("\n" + "="*60)
    guvenli_print(f"📂 RAPORLAR BURAYA KAYDEDİLİYOR: {mevcut_dizin}")
    guvenli_print("="*60 + "\n")

    baslik = f"QA (KALİTE GÜVENCE) RAPORU - {time.strftime('%d.%m.%Y %H:%M')}\n" + "-"*80
    with open("dosyalar.txt", "w", encoding="utf-8") as f: f.write(f"{baslik}\nİÇERİK: PDF, RAR, ZIP, DOCX vb.\n\n")
    with open("sosyal_medya.txt", "w", encoding="utf-8") as f: f.write(f"{baslik}\nİÇERİK: Dış Kaynak / Sosyal Medya\n\n")
    with open("diger_linkler.txt", "w", encoding="utf-8") as f: f.write(f"{baslik}\nİÇERİK: Web Sayfaları (İç ve Dış)\n\n")

def driver_olustur():
    chrome_options = Options()
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
    
    prefs = {"profile.managed_default_content_settings.images": 2}
    chrome_options.add_experimental_option("prefs", prefs)
    chrome_options.page_load_strategy = 'eager' 
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
    driver.set_page_load_timeout(30)
    return driver

# Linkleri "Bulunduğu Sayfa (Kaynak)" ile havuza atıyoruz ve çapa temizliği yapıyoruz
def havuza_kontrol_ekle(hedef_url, kaynak_url):
    if not hedef_url or len(hedef_url) < 5 or "javascript" in hedef_url or "mailto" in hedef_url: return
    
    hedef_url = hedef_url.split('#')[0] # Aynı sayfanın alt linklerini eledik
    
    with SET_KILIDI:
        if hedef_url not in GORDUKLERIM:
            GORDUKLERIM.add(hedef_url)
            IS_KUYRUGU.put(("KONTROL", hedef_url, kaynak_url))

# Dosyalar ve Dış Linkler İçin Python Requests (Gerçek Kontrol)
def gercek_dis_link_kontrol(url):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    try:
        r = requests.head(url, headers=headers, timeout=10, verify=False, allow_redirects=True)
        if r.status_code < 400: return "SAGLAM"
        elif r.status_code in [403, 405, 406, 429]:
            r_get = requests.get(url, headers=headers, timeout=10, verify=False, stream=True)
            if r_get.status_code < 400: return "SAGLAM"
            elif r_get.status_code in [403, 405, 406, 429]: return "SAGLAM_KORUMALI"
            else: return "KIRIK"
        else: return "KIRIK"
    except: return "KIRIK"

# Okulun Kendi İç HTML Sayfaları İçin Selenium Kontrolü
def selenium_link_kontrol(driver, url):
    try:
        js_script = """
            var url = arguments[0];
            var callback = arguments[1];
            fetch(url, {method: 'HEAD', mode: 'no-cors'})
                .then(response => callback(response.status || 200))
                .catch(error => callback(0));
        """
        status_code = driver.execute_async_script(js_script, url)
        if status_code == 0 or status_code == 405:
             js_script_get = """
                var url = arguments[0];
                var callback = arguments[1];
                fetch(url, {method: 'GET', mode: 'no-cors'})
                    .then(r => callback(200))
                    .catch(e => callback(404));
            """
             status_code = driver.execute_async_script(js_script_get, url)

        if status_code == 200: return "SAGLAM"
        elif status_code == 404: return "KIRIK"
        else: return "SAGLAM_KORUMALI" 
    except:
        return "BELİRSİZ"

# Raporlamaya KAYNAK SAYFA eklendi
def tekil_linki_isle(driver, hedef_url, kaynak_url, motor_adi):
    try:
        kucuk_url = hedef_url.lower()
        rapor_metni = ""
        ikon = ""
        
        if "twitter.com" in kucuk_url or "x.com" in kucuk_url:
            rapor_metni = f"[🛡️ KORUMALI] HEDEF: {hedef_url} | KAYNAK: {kaynak_url}"
            dosyaya_yaz("sosyal_medya.txt", rapor_metni)
            guvenli_print(f"      [{motor_adi}] 🛡️  TWITTER: {hedef_url}")
            return

        # Dosyalar DOĞRUDAN REQUESTS ile sorgulanır
        if kucuk_url.endswith(('.pdf', '.rar', '.zip', '.doc', '.docx', '.xls', '.xlsx', '.ppt')):
            durum = gercek_dis_link_kontrol(hedef_url)
            ikon = "✅" if "SAGLAM" in durum else "❌"
            rapor_metni = f"[{durum}] HEDEF: {hedef_url} | KAYNAK: {kaynak_url}"
            dosyaya_yaz("dosyalar.txt", rapor_metni)
            guvenli_print(f"      [{motor_adi}] {ikon} DOSYA: {hedef_url}")

        # Sosyal Medya DOĞRUDAN REQUESTS ile sorgulanır
        elif any(x in kucuk_url for x in ["facebook", "instagram", "linkedin", "youtube", "teknofest"]):
            durum = gercek_dis_link_kontrol(hedef_url)
            ikon = "❌" if "KIRIK" in durum else "✅"
            rapor_metni = f"[{durum}] HEDEF: {hedef_url} | KAYNAK: {kaynak_url}"
            dosyaya_yaz("sosyal_medya.txt", rapor_metni)
            guvenli_print(f"      [{motor_adi}] {ikon} SOSYAL: {hedef_url}")

        else:
            if hedef_url.startswith(KAPSAM_DOMAIN):
                durum = selenium_link_kontrol(driver, hedef_url)
                ikon = "❌" if "KIRIK" in durum else "✅"
                rapor_metni = f"[İÇ LİNK - {durum}] HEDEF: {hedef_url} | KAYNAK: {kaynak_url}"
                dosyaya_yaz("diger_linkler.txt", rapor_metni)
                guvenli_print(f"      [{motor_adi}] {ikon} İÇ LİNK: {hedef_url}")
            else:
                durum = gercek_dis_link_kontrol(hedef_url)
                ikon = "❌" if "KIRIK" in durum else "✅"
                rapor_metni = f"[DIŞ LİNK - {durum}] HEDEF: {hedef_url} | KAYNAK: {kaynak_url}"
                dosyaya_yaz("diger_linkler.txt", rapor_metni)
                guvenli_print(f"      [{motor_adi}] {ikon} DIŞ LİNK: {hedef_url}")
    except: pass

def isci_motor(motor_id):
    motor_adi = f"MOTOR-{motor_id}"
    guvenli_print(f"🟢 [{motor_adi}] Sahaya indi, iş bekliyor...")
    
    driver = driver_olustur()
    wait = WebDriverWait(driver, 6)
    
    while True:
        gorev = IS_KUYRUGU.get() 
        
        if gorev == "BITTI": 
            IS_KUYRUGU.task_done()
            break
            
        islem_tipi = gorev[0]
        
        try:
            # 1. GÖREV: LİNK KONTROL ET VE EKRANA/DOSYAYA YAZ
            if islem_tipi == "KONTROL":
                hedef_url = gorev[1]
                kaynak_url = gorev[2]
                tekil_linki_isle(driver, hedef_url, kaynak_url, motor_adi)
                
            # 2. GÖREV: SAYFAYI AÇ VE İÇİNDEKİ TÜM LİNKLERİ MASAYA YIĞ
            elif islem_tipi == "SAYFA_TARA":
                url = gorev[1]
                guvenli_print(f"\n📂 [{motor_adi}] SAYFA İÇİNE GİRİLDİ (Linkler Toplanıyor): {url}")
                driver.get(url)
                wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
                linkler = driver.find_elements(By.TAG_NAME, "a")
                for a in linkler:
                    # Bulduğumuz linki ve o an içinde bulunduğumuz sayfayı havuza atıyoruz
                    havuza_kontrol_ekle(a.get_attribute("href"), kaynak_url=url)
                    
            # 3. GÖREV: ARŞİV SAYFALARINI GEZ VE KUTULARI TOPLA
            elif islem_tipi == "ARSIV_TARA":
                aid = gorev[1]
                selector = gorev[2]
                sayfa = gorev[3]
                url = f"https://mmf.mehmetakif.edu.tr/tr/contents/{aid}/{sayfa}/-"
                
                guvenli_print(f"➡️ [{motor_adi}] ARŞİV KEŞFİ: Kategori {aid} - Sayfa {sayfa}")
                driver.get(url)
                
                try:
                    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    kutular = driver.find_elements(By.CSS_SELECTOR, selector)
                    
                    if len(kutular) > 0:
                        for kutu in kutular:
                            try:
                                a_lar = kutu.find_elements(By.TAG_NAME, "a")
                                for a in a_lar:
                                    havuza_kontrol_ekle(a.get_attribute("href"), kaynak_url=url)
                            except: continue
                        
                        IS_KUYRUGU.put(("ARSIV_TARA", aid, selector, sayfa + 1))
                except:
                    guvenli_print(f"🛑 [{motor_adi}] ARŞİV BİTTİ: Kategori {aid}")
                    
        except Exception as e:
            pass
            
        finally:
            IS_KUYRUGU.task_done()

    driver.quit()
    guvenli_print(f"🔴 [{motor_adi}] Tüm işler bitti, paydos ediyor.")

def ana_merkez():
    dosyalari_temizle_ve_konum_goster()
    
    guvenli_print("🚀 SİSTEM BAŞLATILIYOR (Tek Motor, %100 Doğruluk)")
    guvenli_print("📥 Görevler Merkezi Masaya Yığılıyor...\n")

    # --- 1. GÖREVLERİ MASAYA YIĞMA AŞAMASI ---
    
    # Anasayfa Görevi
    IS_KUYRUGU.put(("SAYFA_TARA", KAPSAM_DOMAIN))
    
    # Arşiv Görevleri
    IS_KUYRUGU.put(("ARSIV_TARA", "1040", ".group\\/item", 1))
    IS_KUYRUGU.put(("ARSIV_TARA", "1039", ".group\\/item.flex.flex-col.h-full.items-start", 1))
    IS_KUYRUGU.put(("ARSIV_TARA", "1038", ".group\\/item.flex.flex-col.h-full.items-start", 1))
    
    # Sabit Liste Görevleri (Tüm vip listeye tek tek girip linkleri çekecek)
    for url in SABIT_LISTE:
        if url.startswith(KAPSAM_DOMAIN):
            IS_KUYRUGU.put(("SAYFA_TARA", url))
        else:
            havuza_kontrol_ekle(url, kaynak_url="Sabit Liste (Manuel Eklendi)")
            
    # --- 2. MOTORLARI SERBEST BIRAKMA AŞAMASI ---
    guvenli_print(f"\n🔥 {MAX_MOTOR_SAYISI} ADET MOTOR SERBEST BIRAKILIYOR! HÜCUUUM!\n" + "="*50)
    
    motorlar = []
    for i in range(MAX_MOTOR_SAYISI):
        t = threading.Thread(target=isci_motor, args=(i+1,))
        t.start()
        motorlar.append(t)
        
    # --- 3. BEKLEME AŞAMASI ---
    IS_KUYRUGU.join() 
    
    for _ in range(MAX_MOTOR_SAYISI):
        IS_KUYRUGU.put("BITTI")
        
    for t in motorlar:
        t.join()
        
    guvenli_print("\n🎉 BÜYÜK OPERASYON BAŞARIYLA TAMAMLANDI!")

if __name__ == "__main__":
    ana_merkez()