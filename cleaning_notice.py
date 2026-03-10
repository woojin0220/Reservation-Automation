import os
from dotenv import load_dotenv
from notion_client import Client
from datetime import datetime, timedelta, timezone
import pytz
import requests
import uuid

# ✅ Load environment variables
load_dotenv()

# ✅ Notion 설정
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
DATABASE_ID = os.getenv("NOTION_DATABASE_ID")
notion = Client(auth=NOTION_TOKEN)

# ✅ Solapi 설정
SOLAPI_API_KEY = os.getenv("SOLAPI_API_KEY")
SOLAPI_API_SECRET = os.getenv("SOLAPI_API_SECRET")
PF_ID = os.getenv("SOLAPI_PF_ID")
TEMPLATE_ID = os.getenv("SOLAPI_TEMPLATE_ID")  # 기존 즉시 알림용
TEMPLATE_ID_RESERVED = os.getenv("SOLAPI_TEMPLATE_ID_RESERVED")     # 새로 만든 2시간 전 템플릿으로 교체 필요
SENDER_NUMBER = os.getenv("SOLAPI_SENDER_NUMBER")  # 발신번호

# ✅ 사용자 이름 → 전화번호
PHONE_NUMBERS = {
    "홍우진": "01094212941",
    "형준 김": "01038524547",
    "DongHeon Kim": "01094212941",
    "공진우": "01025032123",
    "조익현": "01056303180",
    "DaeGyeong Roh": "01094212941",
    "Hongju Jeong": "01057590790",
    "이서진": "01077642172",
    "유진": "01055901595",
    "919 MS": "01099912281",
}

# 즉시 발송 알림톡
def send_kakao_template(to_number: str, name: str, month: str, day: str, hour: str, clean_type: str):
    payload = {
        "message_id": str(uuid.uuid4()),
        "account_id": SOLAPI_API_KEY,
        "type": "ATA",
        "to": to_number,
        "from": SENDER_NUMBER,
        "kakaoOptions": {
            "pfId": PF_ID,
            "templateId": TEMPLATE_ID,
            "variables": {
                "name": name,
                "month": month,
                "day": day,
                "hour": hour,
                "type": clean_type,
            }
        }
    }

    response = requests.post(
        "https://api.solapi.com/messages/v4/send",
        json=payload,
        headers={"Authorization": f"Bearer {SOLAPI_API_KEY}"}
    )

    if response.status_code == 200:
        print(f"✅ 즉시 전송 성공: {name} ({clean_type})")
        return True
    else:
        print(f"❌ 즉시 전송 실패: {name} ({to_number}) - {response.text}")
        return False

# 예약 발송 알림톡
def send_kakao_template_reserved(to_number: str, name: str, month: str, day: str, hour: str, clean_type: str, scheduled_time_kst: datetime):
    scheduled_time_utc = scheduled_time_kst.astimezone(timezone.utc).isoformat()
    payload = {
        "message_id": str(uuid.uuid4()),
        "account_id": SOLAPI_API_KEY,
        "type": "ATA",
        "to": to_number,
        "from": SENDER_NUMBER,
        "kakaoOptions": {
            "pfId": PF_ID,
            "templateId": TEMPLATE_ID_RESERVED,
            "variables": {
                "name": name,
                "month": month,
                "day": day,
                "hour": hour,
                "type": clean_type,
            }
        },
        "scheduledDate": scheduled_time_utc
    }

    response = requests.post(
        "https://api.solapi.com/messages/v4/send",
        json=payload,
        headers={"Authorization": f"Bearer {SOLAPI_API_KEY}"}
    )

    if response.status_code == 200:
        print(f"🕒 예약 전송 등록 완료: {name} ({clean_type}) {scheduled_time_kst.strftime('%Y-%m-%d %H:%M')}")
        return True
    else:
        print(f"❌ 예약 전송 실패: {name} ({to_number}) - {response.text}")
        return False

# 메인 함수
def notify_cleaning_assignments():
    pages = notion.databases.query(
        database_id=DATABASE_ID,
        filter={"property": "청소 알림", "checkbox": {"equals": False}}
    )['results']

    for page in pages:
        try:
            props = page['properties']
            page_id = page['id']
            date_field = props.get("예약 시간", {}).get("date", {})
            start_str = date_field.get("start")

            if not start_str:
                continue

            KST = pytz.timezone("Asia/Seoul")
            start_time = datetime.fromisoformat(start_str).astimezone(KST)
            month = f"{start_time.month:02}"
            day = f"{start_time.day:02}"
            hour = f"{start_time.hour:02}"

            success = True

            for clean_type_field, clean_type_text in [("앞청소", "앞"), ("뒷청소", "뒷")]:
                people = props.get(clean_type_field, {}).get("people", [])
                if people:
                    person_name = people[0].get("name")
                    if person_name in PHONE_NUMBERS:
                        phone = PHONE_NUMBERS[person_name]

                        # 1. 즉시 발송
                        result_now = send_kakao_template(phone, person_name, month, day, hour, clean_type_text)

                        # 2. 2시간 전 예약 발송
                        reserved_time = start_time - timedelta(hours=2)
                        result_reserved = send_kakao_template_reserved(phone, person_name, month, day, hour, clean_type_text, reserved_time)

                        if not (result_now and result_reserved):
                            success = False
                    else:
                        print(f"⚠️ {person_name} 전화번호 없음")
                        success = False
                else:
                    print(f"⚠️ {clean_type_field} 지정되지 않음")
                    success = False

            if success:
                notion.pages.update(page_id=page_id, properties={"청소 알림": {"checkbox": True}})
                print(f"✅ 알림 발송 및 체크박스 설정 완료: {page_id}")
            else:
                print(f"⚠️ 일부 실패로 체크박스 미변경: {page_id}")

        except Exception as e:
            print(f"⚠️ 처리 중 오류 발생: {e}")

if __name__ == "__main__":
    notify_cleaning_assignments()
