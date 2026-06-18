# Google Play Store App Scraper 🚀

A robust, FastAPI-powered web application designed to scrape, aggregate, deduplicate, and download app metadata from the Google Play Store. The application uses a hybrid scraping approach: Selenium (Headless Chrome) for dynamic page scrolling to extract app IDs, BeautifulSoup for DOM parsing, and `google-play-scraper` to retrieve detailed app metadata. Scraped data is structured and stored in a MongoDB database and can be exported as customized CSV files.

---

## 📸 Interface Preview & Design

The application features a modern, clean web interface styled with Bootstrap and custom CSS, built to be user-friendly with real-time feedback.
- **Dynamic Loader**: When scraping is initiated, a rotating ring loading animation with a center dot indicates background progress.
- **Visuals**: Features a custom background image (`static/tec.jpg`) and a sleek form container (`static/Ai.png` logo).

---

## ✨ Features

- **Dynamic Search Scraping**: Automates headless Google Chrome via Selenium to scroll down search result or category pages and extract all matching app IDs.
- **Automated Data Enrichment**: Queries the Google Play Store API via `google-play-scraper` for comprehensive app metadata including installs, ratings, developer info, release dates, and update history.
- **MongoDB Integration**: Stores app information in MongoDB. It automatically converts release dates into MongoDB-native Datetime fields.
- **Smart Deduplication**: Checks for existing records by App URL to prevent duplicate database writes.
- **Automatic CSV Exporter**:
  - **Download All**: Generates a standard CSV of all database records and uses FastAPI's `BackgroundTask` to clean up the temporary CSV file post-download.
  - **Release Year Filter**: Allows users to input a specific year to filter and download only the apps released in that year.
- **Database Migration Script**: Contains a built-in migration script (`update_dates_in_db`) to convert existing string-based release dates into native Datetime formats.

---

## 🛠️ Tech Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python)
- **Web Server**: [Uvicorn](https://www.uvicorn.org/)
- **Scraping & Parsing**:
  - [Selenium WebDriver](https://www.selenium.dev/) (Headless Chrome)
  - [BeautifulSoup 4](https://www.crummy.com/software/BeautifulSoup/) (DOM parsing)
  - [google-play-scraper](https://github.com/facundoolano/google-play-scraper) (Detailed metadata fetch)
- **Database**: [MongoDB](https://www.mongodb.com/) (using [PyMongo](https://pymongo.readthedocs.io/))
- **Frontend**: HTML5, Vanilla CSS, Bootstrap & Javascript (AJAX Fetch API)
- **Data Handling**: [Pandas](https://pandas.pydata.org/) (used in Jupyter Notebook prototyping)

---

## 📂 Repository Structure

```
App-Scrapping-main/
├── static/
│   ├── Ai.png                    # App Logo (used in HTML & Browser tab)
│   ├── styles.css                # Custom page layout and animations CSS
│   └── tec.jpg                   # Full-page background image
├── templates/
│   └── index.html                # Main user interface template (FastAPI index)
├── main.py                       # Core FastAPI application (routing & logic)
├── requirements.txt              # Python library dependencies
├── play_stor_secraping.ipynb     # Jupyter Notebook playground & prototyping code
└── README.md                     # Project documentation (this file)
```

---

## 📊 Database Schema

For each scraped app, the following schema is stored in MongoDB:

| Field Name | Type | Description |
| :--- | :--- | :--- |
| `App Name` | `String` | The title of the app |
| `App URL` | `String` | Direct Google Play Store details page URL |
| `Support Email` | `String` | Developer support email (defaults to "Not available") |
| `Support Website` | `String` | Developer website link (defaults to "Not available") |
| `Downloads` | `String` | Approximate number of installs (e.g., "1,000,000+") |
| `App Rating` | `Float/String` | Average star rating of the app |
| `About the Developer`| `String` | Developer name |
| `Released On` | `Datetime/Null`| Native MongoDB Datetime of the app release date |
| `Last Updated` | `String` | Human-readable string representation of the last update date |

---

## 🚀 Setup & Installation

### 1. Prerequisites
- **Python**: Version `3.8` or higher installed.
- **Google Chrome**: Needed by Selenium for headless automation.
- **MongoDB**: Access to a MongoDB instance or MongoDB Atlas.

### 2. Clone and Install Dependencies
Open your terminal inside the project root folder and run:
```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install the required packages
pip install -r requirements.txt
```

### 3. Database Configuration
By default, `main.py` connects to a hardcoded MongoDB Atlas cluster. You can customize this connection string on **Line 17** of `main.py`:
```python
client = MongoClient("YOUR_MONGODB_CONNECTION_STRING")
```
> **Tip:** In a production environment, it is highly recommended to load this connection string from an environment variable using `python-dotenv` (which is included in `requirements.txt`).

---

## 🖥️ Usage Guide

### 1. Start the Server
Run the FastAPI development server:
```bash
uvicorn main:app --reload
```
Once started, the application will be accessible at: [http://127.0.0.1:8000](http://127.0.0.1:8000)

### 2. Scrape Apps
1. Navigate to the Google Play Store in your browser and search for a category, app name, or keyword (e.g. `https://play.google.com/store/search?q=workout&c=apps`).
2. Copy the search URL and paste it into the **Scraping URL** input field on the App Scraper web page.
3. Click the **Start** button.
4. The page will display a loading spinner. In the background:
   - Selenium starts a headless Chrome browser.
   - It navigates to the URL and scrolls down repeatedly to load lazy-loaded apps.
   - It extracts the App IDs and retrieves their details.
   - It saves new apps to MongoDB and logs progress to the console.
5. Once complete, you will be redirected back to the home screen.

### 3. Export Data
- **Export All Data**: Click the **Download CSV** button to download a CSV file containing all scraped records from your database.
- **Export by Year**: Enter a year (e.g. `2024`) in the year input box and click **Download in Year** to download a CSV containing apps released specifically during that year.

---

## 🧪 Development Notebook (`play_stor_secraping.ipynb`)
The `play_stor_secraping.ipynb` file contains the initial exploratory data analysis (EDA) and scripting logic. It includes:
- Experiments with direct requests and BeautifulSoup for static HTML.
- Custom implementations for downloading Google Play reviews in batches using continuation tokens.
- Prototypes for transforming review data into Pandas DataFrames for local analysis.
