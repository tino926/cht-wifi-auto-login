#!/usr/bin/env python3
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.by import By
import sys
import time
from datetime import datetime
import requests
import os
from dotenv import load_dotenv

load_dotenv("/mount/projects/auto_login/.env")

USERNAME = os.getenv("USERNAME")
PASSWORD = os.getenv("PASSWORD")
LOG_FILE = "/mount/projects/auto_login/login.log"

import logging
from logging.handlers import RotatingFileHandler

def setup_log():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    handler = RotatingFileHandler(LOG_FILE, maxBytes=1024*1024, backupCount=5, encoding="utf-8")
    handler.setFormatter(logging.Formatter("[%(asctime)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
    logger.addHandler(handler)
    return logger

logger = setup_log()

def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}")
    logger.info(msg)

def check_network():
    try:
        r = requests.get("https://www.google.com", timeout=5)
        return r.status_code == 200
    except:
        return False

def main():
    log("=" * 50)
    log("HiNet Selenium 登入")
    log("=" * 50)
    
    # 先檢查網路
    if check_network():
        log("網路已連線，跳過登入")
        return
    
    log("網路未連線，啟動 Firefox...")
    
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--width=1920")
    options.add_argument("--height=1080")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.set_capability("unhandledPromptBehavior", "dismiss")
    options.add_argument("--window-size=1920,1080")
    
    driver = None
    try:
        service = Service('/usr/local/bin/geckodriver')
        driver = webdriver.Firefox(service=service, options=options)
        
        log("訪問網路...")
        driver.get("http://www.google.com")
        time.sleep(3)
        
        log(f"視窗數: {len(driver.window_handles)}")
        log(f"URL: {driver.current_url[:60]}")
        
        if "wlangw" in driver.current_url or "auth" in driver.current_url or "authweb" in driver.current_url:
            log("需要登入!")
            time.sleep(5)
            
            # 填入帳號
            try:
                user_inputs = driver.find_elements(By.CSS_SELECTOR, "input[name='cht_user']")
                for inp in user_inputs:
                    if inp.is_displayed():
                        inp.clear()
                        inp.send_keys(USERNAME)
                        log(f"填入帳號: {USERNAME}")
                        break
            except Exception as e:
                log(f"填帳號錯誤: {e}")
            
            # 填入密碼
            try:
                pass_inputs = driver.find_elements(By.CSS_SELECTOR, "input[name='passwd']")
                for inp in pass_inputs:
                    if inp.is_displayed():
                        inp.clear()
                        inp.send_keys(PASSWORD)
                        log("填入密碼")
                        break
            except Exception as e:
                log(f"填密碼錯誤: {e}")
            
            # 點擊登入
            clicked = False
            
            # 嘗試多種方式點擊
            for selector in [
                "input[type='submit']",
                "div.enterBtn a",
                "#submit"
            ]:
                try:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    for el in elements:
                        if el.is_displayed():
                            el.click()
                            log(f"點擊: {selector}")
                            clicked = True
                            break
                except:
                    pass
                if clicked:
                    break
            
            # 如果還沒點擊，嘗試 JS
            if not clicked:
                try:
                    driver.execute_script("document.getElementById('cht_member').submit();")
                    log("JS 提交")
                except:
                    log("無法點擊")
            
            time.sleep(5)
            log(f"登入後: {driver.current_url[:60]}")
            
            # 確認頁面
            if "確定" in driver.page_source or "確認" in driver.page_source:
                log("確認頁面!")
                try:
                    for btn in driver.find_elements(By.XPATH, "//*[contains(text(),'確定')]"):
                        if btn.is_displayed():
                            btn.click()
                            log("點擊確定")
                            break
                except:
                    pass
            
            time.sleep(3)
            
            # 處理彈出視窗
            log(f"處理前視窗數: {len(driver.window_handles)}")
            if len(driver.window_handles) > 1:
                log(f"偵測到彈出視窗: {len(driver.window_handles)} 個")
                main_window = driver.window_handles[0]
                for handle in driver.window_handles[1:]:
                    driver.switch_to.window(handle)
                    driver.close()
                    log("關閉彈出視窗")
                driver.switch_to.window(main_window)
            log(f"處理後視窗數: {len(driver.window_handles)}")
            
        else:
            log("已連線")
            
    except Exception as e:
        log(f"錯誤: {e}")
    
    finally:
        # 確保關閉瀏覽器
        if driver:
            log(f"關閉前視窗數: {len(driver.window_handles)}")
            try:
                driver.close()
                log("已關閉分頁")
            except Exception as e:
                log(f"close 錯誤: {e}")
            try:
                driver.quit()
                log("已關閉瀏覽器")
            except Exception as e:
                log(f"quit 錯誤: {e}")
        
        # 檢查網路
        try:
            r = requests.get("https://www.google.com", timeout=5)
            if r.status_code == 200:
                log("✓ 網路連線成功")
        except:
            log("網路檢查失敗")

if __name__ == "__main__":
    log("啟動排程，每 4 小時檢查一次")
    while True:
        main()
        log("等待 1 分鐘...")
        time.sleep(60)
