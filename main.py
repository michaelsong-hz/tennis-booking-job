import requests
from bs4 import BeautifulSoup

# cookies = {
#     'JSESSIONID': 'D953D96D2F13363C7FCA3193599F32D6.ms6',
#     'i18next': 'en',
# }

headers = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-US,en;q=0.9',
    'Cache-Control': 'max-age=0',
    'Connection': 'keep-alive',
    'Content-Type': 'application/x-www-form-urlencoded',
    # 'Cookie': 'JSESSIONID=D953D96D2F13363C7FCA3193599F32D6.ms6; i18next=en',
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
    'userId': 'eqsong.ca@gmail.com',
    'password': 'Michael111@',
}

s = requests.Session()

response = s.post('https://www9.tennisclubsoft.com/burlington/home/login.do', headers=headers, data=data)


headers = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
    'Accept-Language': 'en-US,en;q=0.9',
    'Connection': 'keep-alive',
    # 'Cookie': 'JSESSIONID=D953D96D2F13363C7FCA3193599F32D6.ms6; i18next=en',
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

params = {
    'id': '7',
}

response = s.get(
    'https://www9.tennisclubsoft.com/burlington/home/calendarDayView.do',
    params=params,
    headers=headers,
)

soup = BeautifulSoup(response.content, 'html.parser')
calendar_times = soup.find(class_="calendar")
print(calendar_times.find_all(class_="time"))

for calendar_time in calendar_times.find_all(class_="time"):
    # If time is 6 PM and it can be booked (has the word "Book")
    if calendar_time == "06:00 PM" and calendar_times.find_all(class_="time")[0].parent.find(class_="calbook").string == "Book":
        # Book this time
        calendar_time.parent

print(calendar_times)

