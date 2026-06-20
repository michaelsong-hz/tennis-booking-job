from datetime import datetime, timedelta
import time
import os
import json
from urllib.parse import urlparse
from urllib.parse import parse_qs

from bs4 import BeautifulSoup
import requests
from pocketbase import PocketBase

# Load config if exists
config_data = {}
try:
    with open("config.json") as f:
        config_data = json.load(f)
except FileNotFoundError:
    pass

pb_config = config_data.get("pocketbase", {})
tennis_config = config_data.get("tennis", {})

# Credentials from config or environment
USER_ID = tennis_config.get("user_id") or os.environ.get("TENNIS_USER_ID", "")
PASSWORD = tennis_config.get("password") or os.environ.get("TENNIS_PASSWORD", "")
PB_URL = pb_config.get("url") or os.environ.get("PB_URL", "https://bookstuffapi.michaelsong.me")
PB_ADMIN_EMAIL = pb_config.get("admin_email") or os.environ.get("PB_ADMIN_EMAIL", "")
PB_ADMIN_PASSWORD = pb_config.get("admin_password") or os.environ.get("PB_ADMIN_PASSWORD", "")

# Settings that will be overridden by PocketBase
IS_TENNIS = True
TIMES_TO_BOOK = []
COURT_PRIORITY_LIST = []
TARGET_DATE = ""
TARGET_TIME = ""
TARGET_COURT = 0
RECORD_ID = None

SEARCH_TIME_S = 25

def load_settings_from_pb():
    global IS_TENNIS, TIMES_TO_BOOK, COURT_PRIORITY_LIST, TARGET_DATE, TARGET_TIME, TARGET_COURT, RECORD_ID
    
    if not PB_URL or not PB_ADMIN_EMAIL or not PB_ADMIN_PASSWORD:
        print("Missing PocketBase credentials, skipping PocketBase fetch.")
        return False

    pb = PocketBase(PB_URL)
    try:
        try:
            pb.collection('_superusers').auth_with_password(PB_ADMIN_EMAIL, PB_ADMIN_PASSWORD)
        except Exception:
            pb.admins.auth_with_password(PB_ADMIN_EMAIL, PB_ADMIN_PASSWORD)
            
        records = pb.collection('burlington_tennis_settings').get_full_list()
        
        target_date_str = (datetime.now() + timedelta(days=8)).strftime("%Y-%m-%d")
        
        valid_records = [r for r in records if r.target_date == target_date_str]
        
        if not valid_records:
            print(f"No settings found for target date: {target_date_str}")
            return False
            
        record = valid_records[0]
        RECORD_ID = record.id
        IS_TENNIS = getattr(record, 'is_tennis', True)
        TIMES_TO_BOOK = getattr(record, 'preferred_times', [])
        COURT_PRIORITY_LIST = getattr(record, 'court_priority', [1, 6, 2, 3, 4, 5])
        TARGET_DATE = getattr(record, 'target_date', '')
        TARGET_TIME = getattr(record, 'target_time', '')
        try:
            TARGET_COURT = int(getattr(record, 'target_court', 0) or 0)
        except (ValueError, TypeError):
            TARGET_COURT = 0
        
        print(f"Loaded settings for {target_date_str}: Tennis={IS_TENNIS}, Times={TIMES_TO_BOOK}, Courts={COURT_PRIORITY_LIST}, TargetTime={TARGET_TIME}, TargetCourt={TARGET_COURT}")
        return True
        
    except Exception as e:
        print(f"Error fetching from PocketBase: {e}")
        return False

def clear_target_date_in_pb():
    if not RECORD_ID:
        return
    pb = PocketBase(PB_URL)
    try:
        try:
            pb.collection('_superusers').auth_with_password(PB_ADMIN_EMAIL, PB_ADMIN_PASSWORD)
        except Exception:
            pb.admins.auth_with_password(PB_ADMIN_EMAIL, PB_ADMIN_PASSWORD)
            
        pb.collection('burlington_tennis_settings').update(RECORD_ID, {"target_date": ""})
        print("Cleared target_date in PocketBase.")
    except Exception as e:
        print(f"Error updating PocketBase: {e}")


def login(s):
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-US,en;q=0.9',
        'Cache-Control': 'max-age=0',
        'Connection': 'keep-alive',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Origin': 'https://www9.tennisclubsoft.com',
        'Referer': 'https://www9.tennisclubsoft.com/burlington/home/login.do',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-origin',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
    }

    data = {
        'userId': USER_ID,
        'password': PASSWORD,
    }

    response = s.post('https://www9.tennisclubsoft.com/burlington/home/login.do', headers=headers, data=data)
    if response.status_code == 200:
        print("Logged in")

def get_booking_url(search_date, s) -> [str, int]:
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-US,en;q=0.9',
        'Connection': 'keep-alive',
        'Referer': 'https://www9.tennisclubsoft.com/burlington/home/reportView.do?id=124&workflow=true',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-origin',
        'Sec-Fetch-User': '?1',
        'Upgrade-Insecure-Requests': '1',
    }

    if IS_TENNIS:
        league_id = "7"
    else:
        league_id = "95"

    params = {
        'id': league_id,
    }

    response = s.get(
        'https://www9.tennisclubsoft.com/burlington/home/calendarDayView.do?id={}&iYear={}&iMonth={}&iDate={}'.format(league_id, search_date.year, search_date.month - 1, search_date.day),
        params=params,
        headers=headers,
    )

    return find_booking_url(BeautifulSoup(response.content, 'html.parser'), search_date)

def find_booking_url(soup, search_date) -> [str, int]:
    calendar_times = soup.find(class_="calendar")

    if not calendar_times:
        return "", 0

    if len(soup.find(id="caldaylink").find_all("a")) == 8:
        print("Server time is not " + search_date.strftime("%A, %Y-%m-%d") + " yet")
        return "", 0

    if TARGET_TIME and TARGET_COURT:
        for time_row in calendar_times.find_all('tr')[1:]:
            time_cols = time_row.find_all('td')
            row_time = None
            for col in time_cols:
                time_div = col.find(class_="time")
                if time_div and time_div.string:
                    row_time = time_div.string.strip()
                    break
                    
            if row_time != TARGET_TIME:
                continue
                
            i = TARGET_COURT
            try:
                time_col = time_cols[i - 1] if IS_TENNIS else time_cols[0]
                if time_col and time_col.find(class_="calbook") and time_col.find(class_="calbook").string == "Book":
                    return "https://www9.tennisclubsoft.com/burlington/home/" + time_col.a["href"], i
            except IndexError:
                pass

    fallback_times = [t for t in TIMES_TO_BOOK if t != TARGET_TIME]
    fallback_courts = [c for c in COURT_PRIORITY_LIST if c != TARGET_COURT]

    for target_time in fallback_times:
        for time_row in calendar_times.find_all('tr')[1:]:
            time_cols = time_row.find_all('td')
            row_time = None
            for col in time_cols:
                time_div = col.find(class_="time")
                if time_div and time_div.string:
                    row_time = time_div.string.strip()
                    break
                    
            if row_time != target_time:
                continue
                
            for i in (fallback_courts if IS_TENNIS else [1]):
                try:
                    time_col = time_cols[i - 1] if IS_TENNIS else time_cols[0]
                    if time_col and time_col.find(class_="calbook") and time_col.find(class_="calbook").string == "Book":
                        return "https://www9.tennisclubsoft.com/burlington/home/" + time_col.a["href"], i
                except IndexError:
                    pass

    return "", 0

def book(session, booking_url: str, court_number: int):
    headers = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-CA,en-US;q=0.7,en;q=0.3',
        'Content-Type': 'multipart/form-data; boundary=---------------------------54826210925648975801233937182',
        'Origin': 'https://www9.tennisclubsoft.com',
        'Connection': 'keep-alive',
        'Referer': booking_url,
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'same-origin',
        'Sec-Fetch-User': '?1',
    }

    url_params = parse_qs(urlparse(booking_url).query)
    user_id = url_params['id'][0]
    match_date = url_params['date'][0]
    match_time = url_params['time'][0]
    court_id = url_params['item'][0]

    if IS_TENNIS:
        tennis_court = "{}|Tennis Court {}".format(court_id, court_number)
    else:
        tennis_court = "{}|Pickleball / Practice Court".format(court_id)

    data = '-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="id"\r\n\r\n{}\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="form_in"\r\n\r\nsmarteform\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="StyleNon"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Court"\r\n\r\n{}|Terrain dur intérieur 2\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="space"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Match Type"\r\n\r\n1|Singles Regular Booking|Singles Regular Booking\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="League"\r\n\r\n||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Season"\r\n\r\n5|BTC Single Box 2023|BTC Single Box 2023\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Draws"\r\n\r\n||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Flight"\r\n\r\n||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team One"\r\n\r\n37424|Qing Song|Qing Song\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team_One_Auto"\r\n\r\nQing Song\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team One Score"\r\n\r\n0\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team_Two_Auto"\r\n\r\nMei Yuan\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="TableMiddle"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Player_three_Auto"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Player_Four_Auto"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team Two"\r\n\r\n3170|Guest Player|Guest Player\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Coach1"\r\n\r\n0||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Coach2"\r\n\r\n0||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team Two Score"\r\n\r\n0\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="AdditionalPlayerNames"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="AdditionalPlayerNames2"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="AdditionalPlayerNames3"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Booking Duration"\r\n\r\n60|60 mins|60 min\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="FeeSplit"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Booking Date"\r\n\r\n{}\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="DateDisplay"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Booking Start Time"\r\n\r\n{}\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="EmailNotice"\r\n\r\nEmail Pending|Email Pending|Email Pending\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="SendEmail"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp2"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp3"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp4"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="RecordStatus"\r\n\r\nDraft|Draft|Draft\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="RecreateFees"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="RecordOwner"\r\n\r\n37424|Qing Song|Qing Song\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="CheckBookingRules"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Status"\r\n\r\nBooked|Booked|Booked\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="lock1"\r\n\r\n0\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="EndStyle"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="submitType"\r\n\r\nSubmitted\r\n-----------------------------54826210925648975801233937182--\r\n'.format(user_id, tennis_court, match_date, match_time).encode()

    print("=====MAKING A BOOKING=====")
    print("Date: " + match_date)
    print("Time: " + match_time)
    print("Court: " + tennis_court)

    response = session.post('https://www9.tennisclubsoft.com/burlington/home/newView.do', headers=headers, data=data)
    soup = BeautifulSoup(response.content, 'html.parser')
    if soup.find(class_="error"):
        print("Error booking court")
        print(soup.find(class_="error").text)
    else:
        print("Successfully booked court")
        print("===END MAKING A BOOKING===")
        return True
    print("===END MAKING A BOOKING===")
    return False

def main(search_date, stop_time):
    session = requests.Session()
    login(session)

    booked = False
    while not booked and datetime.now() < stop_time:
        print("Searching...")
        booking_url, court_number = get_booking_url(search_date, session)
        if booking_url:
            booked = book(session, booking_url, court_number)
    if not booked:
        print("No valid court times were found after {}s, aborting".format(SEARCH_TIME_S))

if not load_settings_from_pb():
    print("Skipping execution because target date was not set or no matching configuration found.")
    exit(0)

now = datetime.now()
target = now.replace(hour=23, minute=59, second=55)
delta = target - now

# If it's earlier than 23:59:55, wait for it
if delta > timedelta(0):
    search_datetime = target + timedelta(days=8)
    print("Looking for courts on: " + search_datetime.strftime("%A, %Y-%m-%d"))
    print("Will begin searching today at: " + target.strftime("%Y-%m-%d %X"))
    time.sleep(delta.total_seconds())
    main(search_datetime, datetime.now() + timedelta(seconds=SEARCH_TIME_S))
    clear_target_date_in_pb()
else:
    # Missed the target, maybe we ran it manually?
    search_datetime = now + timedelta(days=8)
    print("Looking for courts on: " + search_datetime.strftime("%A, %Y-%m-%d"))
    main(search_datetime, datetime.now() + timedelta(seconds=SEARCH_TIME_S))
    clear_target_date_in_pb()
