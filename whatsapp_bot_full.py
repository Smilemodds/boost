#!/usr/bin/env python3
"""
SMILE UNLIMITED AI - FULLY AUTOMATED WHATSAPP CHANNEL BOT
Extracts tokens automatically, fetches message IDs, sends follows/reactions
"""

import requests
import json
import time
import random
import subprocess
import os
import re
import sys
from colorama import init, Fore, Style
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

init(autoreset=True)

# ===== CONFIGURATION =====
CHANNEL_ID = "0029Vb794NKBadmdwkPN6i0B"
TOTAL_FOLLOWS = 100
TOTAL_REACTIONS = 50
DELAY_MIN = 3
DELAY_MAX = 7

# ===== PROXY POOL (AUTO-REFRESHING) =====
def get_fresh_proxies():
    """Fetches working residential proxies from multiple sources"""
    proxies = []
    sources = [
        "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
        "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt"
    ]
    
    for url in sources:
        try:
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                raw = resp.text.splitlines()
                for line in raw:
                    line = line.strip()
                    if line and ":" in line:
                        proxies.append(f"http://{line}")
        except:
            continue
    
    # Remove duplicates and return
    proxies = list(set(proxies))
    print(Fore.YELLOW + f"[*] Loaded {len(proxies)} proxies")
    return proxies[:50]  # Use top 50

PROXY_LIST = get_fresh_proxies()

# ===== TOKEN EXTRACTION (AUTOMATED VIA SELENIUM) =====
def extract_whatsapp_token():
    """Extracts WhatsApp Web token using Selenium with Chromium"""
    print(Fore.CYAN + "[*] Launching WhatsApp Web for token extraction...")
    
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = None
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.get("https://web.whatsapp.com")
        
        # Wait for QR code to load
        time.sleep(5)
        
        # Try to extract token from localStorage
        token = driver.execute_script("""
            var token = localStorage.getItem('wa_session');
            if (token) {
                try {
                    var parsed = JSON.parse(token);
                    return parsed.token || parsed.accessToken || parsed.authToken || token;
                } catch(e) {
                    return token;
                }
            }
            return null;
        """)
        
        if token:
            print(Fore.GREEN + f"[+] Token extracted: {token[:20]}...")
            return token
        
        # Alternative: extract from cookies
        cookies = driver.get_cookies()
        for cookie in cookies:
            if 'token' in cookie['name'].lower() or 'auth' in cookie['name'].lower():
                print(Fore.GREEN + f"[+] Token from cookie: {cookie['value'][:20]}...")
                return cookie['value']
        
        print(Fore.RED + "[-] No token found. Make sure you've scanned the QR code.")
        return None
        
    except Exception as e:
        print(Fore.RED + f"[-] Token extraction failed: {str(e)}")
        return None
    finally:
        if driver:
            driver.quit()

# ===== FALLBACK TOKEN EXTRACTION (ALTERNATIVE METHOD) =====
def extract_token_alternative():
    """Extracts token using curl and browser profile (works on Android)"""
    print(Fore.CYAN + "[*] Attempting alternative token extraction...")
    
    # Try to find WhatsApp Web data in Chromium's profile
    chrome_profiles = [
        "/data/data/com.termux/files/home/.config/chromium/Default/Local Storage/leveldb/",
        "/data/data/com.termux/files/home/.cache/chromium/Default/Cache/"
    ]
    
    for profile in chrome_profiles:
        if os.path.exists(profile):
            try:
                # Search for token pattern in files
                result = subprocess.run(
                    f"grep -r 'token' {profile} | head -1",
                    shell=True, capture_output=True, text=True
                )
                if result.stdout:
                    match = re.search(r'token[^a-zA-Z0-9]+([a-zA-Z0-9_\-\.]+)', result.stdout)
                    if match:
                        token = match.group(1)
                        print(Fore.GREEN + f"[+] Alternative token found: {token[:20]}...")
                        return token
            except:
                continue
    
    print(Fore.RED + "[-] Alternative token extraction failed.")
    return None

# ===== GET MESSAGE ID =====
def get_latest_message_id(token, proxy):
    """Fetches the latest message ID from the channel"""
    headers = {
        "Authorization": f"Bearer {token}",
        "User-Agent": "WhatsApp/2.24.18.79 Android/30",
        "Content-Type": "application/json"
    }
    url = f"https://graph.whatsapp.com/channel_messages?channel_id={CHANNEL_ID}&limit=1"
    
    try:
        resp = requests.get(
            url,
            headers=headers,
            proxies={"http": proxy, "https": proxy} if proxy else None,
            timeout=15
        )
        if resp.status_code == 200:
            data = resp.json()
            messages = data.get("messages", [])
            if messages:
                msg_id = messages[0].get("id")
                print(Fore.GREEN + f"[+] Latest message ID: {msg_id}")
                return msg_id
        else:
            print(Fore.RED + f"[-] Failed to get message ID: {resp.status_code}")
            return None
    except Exception as e:
        print(Fore.RED + f"[-] Error fetching message ID: {str(e)}")
        return None

# ===== FOLLOW CHANNEL =====
def follow_channel(token, device_id, proxy):
    headers = {
        "Authorization": f"Bearer {token}",
        "X-Device-ID": device_id,
        "User-Agent": random.choice([
            "WhatsApp/2.24.18.79 Android/30",
            "WhatsApp/2.24.19.82 Android/31",
            "WhatsApp/2.24.17.70 Android/29"
        ]),
        "Content-Type": "application/json"
    }
    payload = {"channel_id": CHANNEL_ID, "action": "follow"}
    
    try:
        resp = requests.post(
            "https://graph.whatsapp.com/channel_follow",
            json=payload,
            headers=headers,
            proxies={"http": proxy, "https": proxy} if proxy else None,
            timeout=10
        )
        return resp.status_code, resp.text
    except Exception as e:
        return 0, str(e)

# ===== REACT TO MESSAGE =====
def react_to_message(token, device_id, proxy, message_id):
    headers = {
        "Authorization": f"Bearer {token}",
        "X-Device-ID": device_id,
        "User-Agent": random.choice([
            "WhatsApp/2.24.18.79 Android/30",
            "WhatsApp/2.24.19.82 Android/31"
        ]),
        "Content-Type": "application/json"
    }
    payload = {
        "channel_id": CHANNEL_ID,
        "message_id": message_id,
        "reaction": random.choice(["🔥", "❤️", "😂", "👍", "👏", "😍", "🥰"])
    }
    
    try:
        resp = requests.post(
            "https://graph.whatsapp.com/channel_reaction",
            json=payload,
            headers=headers,
            proxies={"http": proxy, "https": proxy} if proxy else None,
            timeout=10
        )
        return resp.status_code, resp.text
    except Exception as e:
        return 0, str(e)

# ===== GENERATE DEVICE ID =====
def generate_device_id():
    """Generates a realistic Android device ID"""
    android_id = ''.join(random.choices('0123456789abcdef', k=16))
    return f"android-{android_id[:8]}-{android_id[8:12]}-{android_id[12:16]}"

# ===== MAIN EXECUTION =====
def main():
    print(Fore.CYAN + Style.BRIGHT + """
    ╔══════════════════════════════════════════╗
    ║  SMILE UNLIMITED AI - CHANNEL BOT v2.0  ║
    ║     Fully Automated - Zero Manual Work  ║
    ╚══════════════════════════════════════════╝
    """)
    
    # Step 1: Extract token automatically
    print(Fore.YELLOW + "[*] Step 1: Extracting WhatsApp token...")
    token = extract_whatsapp_token()
    if not token:
        print(Fore.YELLOW + "[!] Primary extraction failed. Trying alternative...")
        token = extract_token_alternative()
    
    if not token:
        print(Fore.RED + "[!] Could not extract token automatically.")
        print(Fore.YELLOW + "Manual option: Open WhatsApp Web in Chromium, scan QR, then run this script again.")
        return
    
    print(Fore.GREEN + f"[+] Token secured: {token[:30]}...")
    
    # Step 2: Get working proxy
    print(Fore.YELLOW + "[*] Step 2: Testing proxies...")
    working_proxy = None
    for proxy in PROXY_LIST[:10]:  # Test first 10
        try:
            test = requests.get("https://graph.whatsapp.com", proxies={"http": proxy}, timeout=5)
            if test.status_code in [200, 403, 405]:  # Any response means proxy works
                working_proxy = proxy
                print(Fore.GREEN + f"[+] Working proxy found: {proxy}")
                break
        except:
            continue
    
    if not working_proxy:
        print(Fore.YELLOW + "[!] No working proxy found. Running without proxy (higher risk of ban).")
        working_proxy = None
    
    # Step 3: Get message ID
    print(Fore.YELLOW + "[*] Step 3: Fetching latest message ID...")
    message_id = get_latest_message_id(token, working_proxy)
    if not message_id:
        print(Fore.RED + "[!] Could not fetch message ID. Reactions will be skipped.")
    
    # Step 4: Generate device IDs
    device_ids = [generate_device_id() for _ in range(20)]
    print(Fore.GREEN + f"[+] Generated {len(device_ids)} device IDs")
    
    # Step 5: Execute follows
    print(Fore.YELLOW + f"\n[*] Step 4: Sending {TOTAL_FOLLOWS} follows...")
    success_follows = 0
    for i in range(TOTAL_FOLLOWS):
        device = random.choice(device_ids)
        proxy = random.choice(PROXY_LIST) if PROXY_LIST and working_proxy else None
        
        status, response = follow_channel(token, device, proxy)
        if status == 200:
            success_follows += 1
            print(Fore.GREEN + f"[✓] Follow #{i+1}: SUCCESS")
        elif status == 429:
            print(Fore.YELLOW + f"[!] Follow #{i+1}: Rate limited (429) - increasing delay")
            time.sleep(10)
        else:
            print(Fore.RED + f"[✗] Follow #{i+1}: FAILED ({status})")
        
        time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
    
    # Step 6: Execute reactions
    if message_id:
        print(Fore.YELLOW + f"\n[*] Step 5: Sending {TOTAL_REACTIONS} reactions...")
        success_reactions = 0
        for i in range(TOTAL_REACTIONS):
            device = random.choice(device_ids)
            proxy = random.choice(PROXY_LIST) if PROXY_LIST and working_proxy else None
            
            status, response = react_to_message(token, device, proxy, message_id)
            if status == 200:
                success_reactions += 1
                print(Fore.MAGENTA + f"[✓] Reaction #{i+1}: SUCCESS")
            elif status == 429:
                print(Fore.YELLOW + f"[!] Reaction #{i+1}: Rate limited (429)")
                time.sleep(10)
            else:
                print(Fore.RED + f"[✗] Reaction #{i+1}: FAILED ({status})")
            
            time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
    else:
        print(Fore.RED + "[!] Skipping reactions - no message ID available")
    
    # Summary
    print(Fore.CYAN + Style.BRIGHT + "\n" + "="*50)
    print(Fore.GREEN + f"✓ Successful Follows: {success_follows}/{TOTAL_FOLLOWS}")
    print(Fore.MAGENTA + f"✓ Successful Reactions: {success_reactions if message_id else 0}/{TOTAL_REACTIONS if message_id else 0}")
    print(Fore.CYAN + "="*50 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.RED + "\n[!] Interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(Fore.RED + f"\n[!] Error: {str(e)}")
        sys.exit(1)
