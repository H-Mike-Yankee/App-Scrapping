from fastapi import FastAPI, HTTPException, Form, Query
from fastapi.responses import RedirectResponse, FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from google_play_scraper import app as play_store_app
from pymongo import MongoClient
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
from datetime import datetime
from starlette.background import BackgroundTask
from pathlib import Path
import time
import csv
import os

# MongoDB connection setup
client = MongoClient("mongodb+srv://mesasa7607:ccnBYy7XAIKry8LI@fastapi.iw8vi.mongodb.net/?retryWrites=true&w=majority&appName=FastAPI")
db = client["play_store_data"]
collection = db["apps"]

app = FastAPI()

# Mount the static directory
app.mount("/static", StaticFiles(directory="static"), name="static")

# Function to convert string date to datetime
def convert_release_date_to_datetime(date_str):
    try:
        return datetime.strptime(date_str, "%b %d, %Y")
    except ValueError:
        return None

# Migration script to convert 'Released On' to datetime for all apps with string dates
def update_dates_in_db():
    print("Starting to update dates...")
    for app in collection.find({"Released On": {"$type": "string"}}):
        released_on = app.get("Released On")
        if isinstance(released_on, str):
            converted_date = convert_release_date_to_datetime(released_on)
            if converted_date:
                # Update the document with the converted date
                collection.update_one(
                    {"_id": app["_id"]}, 
                    {"$set": {"Released On": converted_date}}
                )
    print("Dates updated successfully!")

# Function to extract all app IDs by simulating scrolling
def get_all_app_ids(search_url):
    app_ids = set()
    consecutive_empty_scrolls = 0

    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    driver = webdriver.Chrome(options=chrome_options)
    try:
        driver.get(search_url)
        time.sleep(3)

        last_height = driver.execute_script("return document.body.scrollHeight")
        
        while consecutive_empty_scrolls < 3:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            app_elements = soup.select("a[href^='/store/apps/details']")

            new_ids_count = 0

            for app_elem in app_elements:
                href = app_elem.get("href")
                app_id = href.split("id=")[1].split("&")[0]
                if app_id not in app_ids:
                    app_ids.add(app_id)
                    new_ids_count += 1
            
            if new_ids_count == 0:
                consecutive_empty_scrolls += 1
            else:
                consecutive_empty_scrolls = 0

            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                consecutive_empty_scrolls += 1
            last_height = new_height

    finally:
        driver.quit()

    return list(app_ids)

@app.get("/", response_class=HTMLResponse)
async def read_index():
    index_path = Path("templates/index.html")
    return index_path.read_text()

@app.post("/start-scraping")
async def add_apps_from_search(search_url: str = Form(...)):
    try:
        app_ids = get_all_app_ids(search_url)
        if not app_ids:
            raise HTTPException(status_code=404, detail="No apps found for the given search URL.")
        
        new_apps_added = 0
        
        for app_id in app_ids:
            try:
                existing_app = collection.find_one({"App URL": f"https://play.google.com/store/apps/details?id={app_id}"})
                
                if existing_app is None:
                    app_details = play_store_app(app_id)
                    released_date = app_details.get('released', 'Jan 01, 1970')
                    try:
                        released_on = datetime.strptime(released_date, "%b %d, %Y")
                    except ValueError:
                        released_on = None
                    
                    app_data = {
                        "App Name": app_details['title'],
                        "App URL": f"https://play.google.com/store/apps/details?id={app_id}",
                        "Support Email": app_details.get('developerEmail', 'Not available'),
                        "Support Website": app_details.get('developerWebsite', 'Not available'),
                        "Downloads": app_details.get('installs', 'Not available'),
                        "App Rating": app_details.get('score', 'Not available'),
                        "About the Developer": app_details.get('developer', 'Not available'),
                        "Released On": released_on,
                        "Last Updated": datetime.fromtimestamp(app_details.get('updated', 0)).strftime("%b %d, %Y")
                    }
                    collection.insert_one(app_data)
                    new_apps_added += 1
                    print(f"Added new app: {app_data['App Name']}")
                else:
                    print(f"Skipped existing app: {existing_app['App Name']}")

            except Exception as e:
                print(f"Error fetching details for app ID {app_id}: {e}")
        
        return RedirectResponse(url="/", status_code=303)

    except HTTPException as e:
        print(f"HTTPException: {e.detail}")
        raise e
    except Exception as e:
        print(f"Error processing apps from search URL: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing apps from search URL: {e}")

@app.get("/download-apps")
async def get_apps():
    try:
        apps = list(collection.find({}, {"_id": 0}))
        if not apps:
            return {"message": "No app data available in the database."}

        csv_file_path = "app_data.csv"
        try:
            with open(csv_file_path, "w", newline='', encoding='utf-8') as file:
                writer = csv.DictWriter(file, fieldnames=[ 
                    "App Name", "App URL", "Support Email", "Support Website",
                    "Downloads", "App Rating", "About the Developer", "Released On", "Last Updated"
                ])
                writer.writeheader()
                writer.writerows(apps)
            
            response = FileResponse(csv_file_path, filename="app_data.csv", media_type="text/csv")
            response.background = BackgroundTask(lambda: os.remove(csv_file_path))
            return response

        except Exception as e:
            print(f"Error creating or sending CSV file: {e}")
            raise HTTPException(status_code=500, detail=f"Error creating or sending CSV file: {e}")

    except Exception as e:
        print(f"Error retrieving apps: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving apps: {e}")
@app.get("/download-apps-released-in-year")
async def download_apps_released_in_year(year: int = Query(...)):
    try:
        # Validate the year
        current_year = datetime.now().year
        if year < 2000 or year > current_year:
            raise HTTPException(status_code=400, detail="Invalid year. Please enter a valid year.")
        
        # Define the start and end dates for the given year
        start_date = datetime(year, 1, 1)  # First day of the given year
        end_date = datetime(year + 1, 1, 1)  # First day of the next year

        # Fetch apps released within the year range
        apps = list(collection.find({"Released On": {"$gte": start_date, "$lt": end_date}}, {"_id": 0}))

        # If no apps found, return an error
        if not apps:
            raise HTTPException(status_code=404, detail=f"No apps found for the year {year}.")

        # Save the data to a CSV file
        csv_file_path = f"apps_released_in_{year}.csv"
        try:
            with open(csv_file_path, "w", newline='', encoding='utf-8') as file:
                writer = csv.DictWriter(file, fieldnames=[ 
                    "App Name", "App URL", "Support Email", "Support Website",
                    "Downloads", "App Rating", "About the Developer", "Released On", "Last Updated"
                ])
                writer.writeheader()
                writer.writerows(apps)
            
            response = FileResponse(csv_file_path, filename=f"apps_released_in_{year}.csv", media_type="text/csv")
            response.background = BackgroundTask(lambda: os.remove(csv_file_path))
            return response

        except Exception as e:
            print(f"Error creating or sending CSV file: {e}")
            raise HTTPException(status_code=500, detail=f"Error creating or sending CSV file: {e}")

    except Exception as e:
        print(f"Error retrieving apps: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving apps: {e}")
