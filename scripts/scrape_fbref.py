#!/usr/bin/env python3
"""
Scrape FBref Premier League standard stats table
Extracts player statistics and saves to CSV
"""

import requests
from bs4 import BeautifulSoup
import csv
import time
import logging
from datetime import datetime

def scrape_fbref_premier_league():
    """
    Scrape Premier League standard stats from FBref
    Returns CSV data and saves to fbref_data.csv
    """
    
    url = "https://fbref.com/en/comps/9/Premier-League-Stats"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        logging.info(f"Scraping FBref: {url}")
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find the standard stats table
        stats_table = soup.find('table', {'id': 'stats_standard'})
        
        if not stats_table:
            logging.error("Could not find stats_standard table")
            return None
        
        # Extract headers
        header_row = stats_table.find('thead')
        if not header_row:
            logging.error("Could not find table headers")
            return None
        
        headers = []
        for th in header_row.find_all('th'):
            header_text = th.get_text(strip=True)
            if header_text and header_text != 'Rk':  # Skip rank column
                headers.append(header_text)
        
        # Extract data rows
        tbody = stats_table.find('tbody')
        if not tbody:
            logging.error("Could not find table body")
            return None
        
        rows_data = []
        for tr in tbody.find_all('tr'):
            # Skip header rows within tbody
            if tr.find('th', {'scope': 'col'}):
                continue
                
            row_data = []
            cells = tr.find_all(['td', 'th'])
            
            for i, cell in enumerate(cells):
                if i == 0:  # Skip rank column
                    continue
                    
                cell_text = cell.get_text(strip=True)
                row_data.append(cell_text)
            
            if row_data and len(row_data) > 5:  # Ensure we have meaningful data
                rows_data.append(row_data)
        
        # Save to CSV
        csv_filename = 'fbref_data.csv'
        
        with open(csv_filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Write headers
            writer.writerow(headers)
            
            # Write data rows
            for row in rows_data:
                # Pad row if needed to match header count
                while len(row) < len(headers):
                    row.append('')
                
                # Truncate if too long
                if len(row) > len(headers):
                    row = row[:len(headers)]
                
                writer.writerow(row)
        
        logging.info(f"Successfully scraped {len(rows_data)} player records")
        logging.info(f"Data saved to {csv_filename}")
        
        return {
            'filename': csv_filename,
            'headers': headers,
            'row_count': len(rows_data),
            'scraped_at': datetime.now().isoformat()
        }
        
    except requests.RequestException as e:
        logging.error(f"Request error: {e}")
        return None
    except Exception as e:
        logging.error(f"Scraping error: {e}")
        return None

def main():
    """Main function to run the scraper"""
    logging.basicConfig(level=logging.INFO)
    
    print("🏈 Scraping FBref Premier League Data...")
    result = scrape_fbref_premier_league()
    
    if result:
        print(f"✅ Success! Scraped {result['row_count']} players")
        print(f"📄 Data saved to: {result['filename']}")
        print(f"📊 Columns: {len(result['headers'])}")
        print(f"🕒 Scraped at: {result['scraped_at']}")
    else:
        print("❌ Failed to scrape data")
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())