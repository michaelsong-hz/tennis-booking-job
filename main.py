from datetime import datetime, timedelta
import time
from urllib.parse import urlparse
from urllib.parse import parse_qs

from bs4 import BeautifulSoup
import requests

# Login credentials
USER_ID = "eqsong.ca@gmail.com"
PASSWORD = "Michael111@"

# True for tennis, False for pickleball
IS_TENNIS = True
# IS_TENNIS = False

# Priority is getting a good time - 8 PM and then 9 PM
# Then try to get courts in the order: 1, 6, 2, 3, 4, 5

# List of times to book
TIMES_TO_BOOK = {"08:00 PM", "09:00 PM", "10:00 PM"}

# Priority of tennis courts
COURT_PRIORITY_LIST = [1, 6, 2, 3, 4, 5]

# Number of seconds to search for courts
SEARCH_TIME_S = 25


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
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36',
        'sec-ch-ua': '"Google Chrome";v="113", "Chromium";v="113", "Not-A.Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
    }

    data = {
        'userId': USER_ID,
        'password': PASSWORD,
    }

    response = s.post('https://www9.tennisclubsoft.com/burlington/home/login.do', headers=headers, data=data)
    if response.status_code == 200:
        print("Logged in")

# def get_league_name(s):
#     headers = {
#         'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/115.0',
#         'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8',
#         'Accept-Language': 'en-CA,en-US;q=0.7,en;q=0.3',
#         # 'Accept-Encoding': 'gzip, deflate, br',
#         'Connection': 'keep-alive',
#         # 'Cookie': 'burlington=37424; JSESSIONID=943B45CDC2D389041F21BA07E975FEEF.ms6',
#         'Upgrade-Insecure-Requests': '1',
#         'Sec-Fetch-Dest': 'document',
#         'Sec-Fetch-Mode': 'navigate',
#         'Sec-Fetch-Site': 'none',
#         'Sec-Fetch-User': '?1',
#     }

#     response = s.get(
#         'https://www9.tennisclubsoft.com/burlington/home/newView.do?id=304&calendar=7&item=19&date=2024-06-28&time=10:00%20PM',
#         headers=headers,
#     )
#     print(response)
#     BeautifulSoup(response.content, 'html.parser')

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
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36',
        'sec-ch-ua': '"Google Chrome";v="113", "Chromium";v="113", "Not-A.Brand";v="24"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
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

    # 8 is incorrect, not current day yet
    # 7 is correct, continue with booking
    # if len(soup.find(id="caldaylink").find_all("a")) == 8:
    #     print("Server time is not " + search_datetime.strftime("%A, %Y-%m-%d") + " yet")
    #     return "", 0

    for time_row in calendar_times.find_all('tr')[1:]:
        time_cols = time_row.find_all('td')
        for i in COURT_PRIORITY_LIST:
            if IS_TENNIS:
                time_col = time_cols[i - 1]
            else:
                time_col = time_cols[0]
            if time_col.find(class_="calbook") and time_col.find(class_="calbook").string == "Book" and time_col.find(class_="time").string in TIMES_TO_BOOK:
                return "https://www9.tennisclubsoft.com/burlington/home/" + time_col.a["href"], i
    return "", 0

def book(session, booking_url: str, court_number: int):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:109.0) Gecko/20100101 Firefox/114.0',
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

    # 1|Tennis Court 1
    # 20|Tennis Court 6
    tennis_court = "{}|Tennis Court {}".format(court_id, court_number)

    data = '-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="id"\r\n\r\n{}\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="form_in"\r\n\r\nsmarteform\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="StyleNon"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Court"\r\n\r\n{}|Terrain dur intérieur 2\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="space"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Match Type"\r\n\r\n1|Singles Regular Booking|Singles Regular Booking\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="League"\r\n\r\n||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Season"\r\n\r\n5|BTC Single Box 2023|BTC Single Box 2023\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Draws"\r\n\r\n||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Flight"\r\n\r\n||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team One"\r\n\r\n37424|Qing Song|Qing Song\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team_One_Auto"\r\n\r\nQing Song\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team One Score"\r\n\r\n0\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team_Two_Auto"\r\n\r\nMei Yuan\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="TableMiddle"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Player_three_Auto"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Player_Four_Auto"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team Two"\r\n\r\n3170|Guest Player|Guest Player\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Coach1"\r\n\r\n0||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Coach2"\r\n\r\n0||\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Team Two Score"\r\n\r\n0\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="AdditionalPlayerNames"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="AdditionalPlayerNames2"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="AdditionalPlayerNames3"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Booking Duration"\r\n\r\n60|60 mins|60 min\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="FeeSplit"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Booking Date"\r\n\r\n{}\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="DateDisplay"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Booking Start Time"\r\n\r\n{}\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="EmailNotice"\r\n\r\nEmail Pending|Email Pending|Email Pending\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="SendEmail"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp2"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp3"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="ShowUp4"\r\n\r\nNo|No|No\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="RecordStatus"\r\n\r\nDraft|Draft|Draft\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="RecreateFees"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="RecordOwner"\r\n\r\n37424|Qing Song|Qing Song\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="CheckBookingRules"\r\n\r\nYes|Yes|Yes\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="Status"\r\n\r\nBooked|Booked|Booked\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="lock1"\r\n\r\n0\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="EndStyle"\r\n\r\n\r\n-----------------------------54826210925648975801233937182\r\nContent-Disposition: form-data; name="submitType"\r\n\r\nSubmitted\r\n-----------------------------54826210925648975801233937182--\r\n'.format(user_id, tennis_court, match_date, match_time).encode()

    print("=====MAKING A BOOKING=====")
    print("Date: " + match_date)
    print("Time: " + match_time)
    print("Court: Tennis Court " + str(court_number))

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
    # get_league_name(session)

    booked = False
    while not booked and datetime.now() < stop_time:
        print("Searching...")
        booking_url, court_number = get_booking_url(search_date, session)
        if booking_url:
            booked = book(session, booking_url, court_number)
    if not booked:
        print("No valid court times were found after {}s, aborting".format(SEARCH_TIME_S))

now = datetime.now()
target = now.replace(hour=23, minute=59, second=55)
delta = target - now
if delta > timedelta(0):
    search_datetime = target + timedelta(days=8)
    print("Looking for courts on: " + search_datetime.strftime("%A, %Y-%m-%d"))
    print("Will begin searching today at: " + target.strftime("%Y-%m-%d %X"))
    time.sleep(delta.total_seconds())
    main(search_datetime, datetime.now() + timedelta(seconds=SEARCH_TIME_S))
