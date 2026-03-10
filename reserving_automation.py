import os
from dotenv import load_dotenv
from notion_client import Client
from datetime import datetime, timedelta, timezone
import pytz
import requests
import uuid
import hmac
import hashlib
import time
import json
from solapi import SolapiMessageService
from solapi.model import RequestMessage, SendRequestConfig
from solapi.model.kakao.kakao_option import KakaoOption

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
TEMPLATE_ID = os.getenv("SOLAPI_TEMPLATE_ID")  # 즉시 알림용
TEMPLATE_ID_RESERVED = os.getenv("SOLAPI_TEMPLATE_ID_RESERVED")  # 2시간 전 예약 알림용
TEMPLATE_ID_CUSTOMER = os.getenv("SOLAPI_TEMPLATE_ID_CUSTOMER")  # 고객 발송용
TEMPLATE_ID_CUSTOMER_RESERVED = os.getenv("SOLAPI_TEMPLATE_ID_CUSTOMER_RESERVED")  # 고객 입실 2시간 전 예약 발송용
SENDER_NUMBER = os.getenv("SOLAPI_SENDER_NUMBER")

message_service = SolapiMessageService(SOLAPI_API_KEY, SOLAPI_API_SECRET)


# ✅ 사용자 이름 → 전화번호
PHONE_NUMBERS = {
    "홍우진": "01094212941",
    "형준 김": "01038524547",
    "DongHeon Kim": "01029390532",
    "공진우": "01025032123",
    "조익현": "01056303180",
    "DaeGyeong Roh": "01055049957",
    "Hongju Jeong": "01057590790",
    "이서진": "01077642172",
    "유진": "01055901595",
    "919 MS": "01099912281",
}
# ✅ HMAC 인증 헤더 생성
# def get_auth_header():
#     api_key = SOLAPI_API_KEY
#     api_secret = SOLAPI_API_SECRET
#     date = str(int(time.time() * 1000))

#     signature = hmac.new(
#         bytes(api_secret, "utf-8"),
#         bytes(date, "utf-8"),
#         hashlib.sha256
#     ).hexdigest()

#     headers = {
#         "Authorization": f"HMAC-SHA256 apiKey={api_key}, date={date}, salt={signature}",
#         "Content-Type": "application/json"
#     }
#     print("📦 인증 헤더:", headers)
#     return headers


# 즉시 발송
def send_kakao_template(to_number: str, name: str, month: str, day: str, hour: str, clean_type: str):
    variables = {
        "#{name}": str(name),
        "#{month}": str(month),
        "#{day}": str(day),
        "#{hour}": str(hour),
        "#{type}": str(clean_type),
    }

    kakao_option = KakaoOption(
        pf_id=PF_ID,
        template_id=TEMPLATE_ID,
        variables=variables
    )

    message = RequestMessage(
        from_ = SENDER_NUMBER,
        to = to_number,
        kakao_options=kakao_option,
    )
    
    try:
        message_service.send(message)
        print("📬 즉시 발송 응답:")
        return True

    except Exception as e:
        print("❌ 메시지 발신 실패 오류 발생")
        print(vars(e))
        return False


# 예약 발송
def send_kakao_template_reserved(to_number: str, name: str, month: str, day: str, hour: str, clean_type: str, scheduled_time_kst: datetime):
    variables = {
        "#{name}": str(name),
        "#{month}": str(month),
        "#{day}": str(day),
        "#{hour}": str(hour),
        "#{type}": str(clean_type),
    }

    kakao_option = KakaoOption(
        pf_id=PF_ID,
        template_id=TEMPLATE_ID_RESERVED,
        variables=variables
    )

    message = RequestMessage(
        from_ = SENDER_NUMBER,
        to = to_number,
        kakao_options=kakao_option,
    )

    request_config = SendRequestConfig(scheduled_date=scheduled_time_kst)

    try:
        message_service.send(message, request_config)
        print("📬 예약 발송 응답:")
        return True

    except Exception as e:
        print("❌ 예약 메시지 발신 실패 오류 발생")
        print(vars(e))
        return False
    
def send_kakao_template_customer(to_number: str, year: str, month: str, day: str, time: str):
    variables = {
        "#{year}": str(year),
        "#{month}": str(month),
        "#{day}": str(day),
        "#{time}": str(time),
    }

    kakao_option = KakaoOption(
        pf_id=PF_ID,
        template_id=TEMPLATE_ID_CUSTOMER,
        variables=variables
    )

    message = RequestMessage(
        from_ = SENDER_NUMBER,
        to = to_number,
        kakao_options=kakao_option,
    )
    
    try:
        message_service.send(message)
        print("📬 고객 즉시 발송 응답:")
        return True

    except Exception as e:
        print("❌ 메시지 발신 실패 오류 발생")
        print(vars(e))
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

                        if clean_type_field == "앞청소":
                            # 기준: 예약 시작
                            clean_time = start_time - timedelta(hours=1)
                            scheduled_time = clean_time - timedelta(hours=2)
                        else:
                            # 기준: 예약 종료 (end가 없으면 start + 2시간 가정)
                            end_str = date_field.get("end")
                            if end_str:
                                clean_time = datetime.fromisoformat(end_str).astimezone(KST)
                            else:
                                clean_time = start_time + timedelta(hours=2)
                            scheduled_time = clean_time - timedelta(hours=2)

                        # 메시지에 들어갈 시간 정보
                        month = f"{clean_time.month:02}"
                        day = f"{clean_time.day:02}"
                        hour = f"{clean_time.hour:02}"

                        result_now = send_kakao_template(phone, person_name, month, day, hour, clean_type_text)
                        result_reserved = send_kakao_template_reserved(phone, person_name, month, day, hour, clean_type_text, scheduled_time)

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


def send_kakao_template_customer_reserved(to_number, scheduled_time_kst: datetime):

    kakao_option = KakaoOption(
        pf_id=PF_ID,
        template_id=TEMPLATE_ID_CUSTOMER_RESERVED,
    )

    message = RequestMessage(
        from_ = SENDER_NUMBER,
        to = to_number,
        kakao_options=kakao_option,
    )

    request_config = SendRequestConfig(scheduled_date=scheduled_time_kst)

    try:
        message_service.send(message, request_config)
        print("📬 고객 예약 발송 응답:")
        return True

    except Exception as e:
        print("❌ 예약 메시지 발신 실패 오류 발생")
        print(vars(e))
        return False
    
def notify_customer_confirmations():
    pages = notion.databases.query(
        database_id=DATABASE_ID,
        filter={"property": "예약 문자 발송", "checkbox": {"equals": False}}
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
            year = f"{start_time.year}"
            month = f"{start_time.month:02}"
            day = f"{start_time.day:02}"

            # ===== 시간 범위 형식 =====
            start_display = start_time.strftime("%I%p").lstrip("0").upper()  # 예: 9AM, 11PM

            end_str = date_field.get("end")
            if end_str:
                end_time = datetime.fromisoformat(end_str).astimezone(KST)
            else:
                end_time = start_time + timedelta(hours=2)

            is_next_day = start_time.date() != end_time.date()
            end_display = end_time.strftime("%I%p").lstrip("0").upper()

            if is_next_day:
                time_str = f"{start_display} ~ 익일 {end_display}"
            else:
                time_str = f"{start_display} ~ {end_display}"
            # ========================

            customer_phone = props.get("Customer Phone Number", {}).get("phone_number")
            if not customer_phone:
                print(f"⚠️ 고객 전화번호 없음: {page_id}")
                continue

            result_now = send_kakao_template_customer(customer_phone, year, month, day, time_str)
            result_reserved = send_kakao_template_customer_reserved(customer_phone, start_time - timedelta(hours=2))

            if result_now and result_reserved:
                notion.pages.update(page_id=page_id, properties={"예약 문자 발송": {"checkbox": True}})
                print(f"✅ 고객 문자 발송 및 체크 완료: {page_id}")
            else:
                print(f"⚠️ 고객 문자 발송 실패: {page_id}")

        except Exception as e:
            print(f"❌ 고객 문자 처리 중 오류 발생: {e}")

if __name__ == "__main__":
    notify_cleaning_assignments()
    notify_customer_confirmations()  