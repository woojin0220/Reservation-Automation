import os
from dotenv import load_dotenv
from notion_client import Client
from datetime import datetime, timedelta
import pytz

# ✅ Load environment variables
load_dotenv()

# ✅ Notion API 설정
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
DATABASE_ID = os.getenv("NOTION_DATABASE_ID")
notion = Client(auth=NOTION_TOKEN)

# ✅ 사용자 이름 → Notion 사용자 ID 매핑 (게스트 포함)
NAME_TO_ID = {
    "형준 김": "4380a751-aded-451e-a504-80c738e094bc",
    "홍우진": "4b582d57-0a8a-41d9-b284-37920fd35dbb",
    "919 MS": "104d872b-594c-8193-bc28-0002be0506f7",
    "조익현": "f7d5d1a8-4656-43fc-b4eb-2f185c9ffef8",
    "DongHeon Kim": "180d872b-594c-8163-859f-00029f6f748e",
    "Hongju Jeong": "dd677e81-653a-46d5-81f1-5778b2ecb964",
    "DaeGyeong Roh": "cfdaa5f7-2c01-44c5-a957-79e504383e4b",
    "유진": "e21666fa-a876-47cf-ac92-b80d29acb46d",
    "공진우": "7fd8bf0b-15fa-4f40-ac2c-9c43f38bb767",
    "이서진": "f28d30d8-0cba-4e33-a0fc-c36b44eef490"
}

# ✅ 청소 당번표 (요일별 시간대 → 담당자 이름)
CLEANING_SCHEDULE = {
    "월요일": {
        (0, 11): "Hongju Jeong",
        (11, 16): "Hongju Jeong",
        (16, 20): "Hongju Jeong",
        (20, 24): "919 MS",
    },
    "화요일": {
        (0, 11): "DongHeon Kim",
        (11, 16): "DongHeon Kim",
        (16, 20): "DongHeon Kim",
        (20, 24): "DaeGyeong Roh",
    },
    "수요일": {
        (0, 11): "홍우진",
        (11, 16): "홍우진",
        (16, 20): "홍우진",
        (20, 24): "919 MS",
    },
    "목요일": {
        (0, 11): "조익현",
        (11, 16): "DaeGyeong Roh",
        (16, 20): "DaeGyeong Roh",
        (20, 24): "이서진",
    },
    "금요일": {
        (0, 11): "Hongju Jeong",
        (11, 16): "DongHeon Kim",
        (16, 20): "공진우",
        (20, 24): "홍우진",
    },
    "토요일": {
        (0, 11): "공진우",
        (11, 16): "공진우",
        (16, 24): "조익현",
    },
    "일요일": {
        (0, 11): "이서진",
        (11, 16): "이서진",
        (16, 24): "유진",
    },
}

# 요일/시간 → 청소 담당자 이름 반환
def get_cleaner(when: datetime) -> str:
    weekday = when.strftime("%A")
    weekday_kr = {
        "Monday": "월요일",
        "Tuesday": "화요일",
        "Wednesday": "수요일",
        "Thursday": "목요일",
        "Friday": "금요일",
        "Saturday": "토요일",
        "Sunday": "일요일",
    }[weekday]

    hour = when.hour
    schedule = CLEANING_SCHEDULE.get(weekday_kr, {})
    for (start, end), person in schedule.items():
        if start <= hour < end:
            return person
    return None

# 메인 로직
def assign_cleaners():
    pages = notion.databases.query(
        database_id=DATABASE_ID,
        filter={
            "or": [
                {"property": "앞청소", "people": {"is_empty": True}},
                {"property": "뒷청소", "people": {"is_empty": True}},
            ]
        }
    )["results"]

    for page in pages:
        props = page["properties"]
        page_id = page["id"]

        try:
            date_field = props.get("예약 시간", {}).get("date", {})
            start_str = date_field.get("start")
            end_str = date_field.get("end", start_str)

            if not start_str:
                print(f"❌ 예약 시간이 없음 → 건너뜀: {props['예약자명']['title'][0]['text']['content']}")
                continue

            KST = pytz.timezone("Asia/Seoul")
            start_time = datetime.fromisoformat(start_str).astimezone(KST)
            end_time = datetime.fromisoformat(end_str).astimezone(KST)

            before_clean_name = get_cleaner(start_time - timedelta(hours=1))
            after_clean_name = get_cleaner(end_time)

            updates = {}

            if before_clean_name:
                cleaner_id = NAME_TO_ID.get(before_clean_name)
                if cleaner_id:
                    updates["앞청소"] = {"people": [{"id": cleaner_id}]}
                else:
                    print(f"⚠️ 앞청소 담당자 '{before_clean_name}'의 ID를 찾을 수 없음")

            if after_clean_name:
                cleaner_id = NAME_TO_ID.get(after_clean_name)
                if cleaner_id:
                    updates["뒷청소"] = {"people": [{"id": cleaner_id}]}
                else:
                    print(f"⚠️ 뒷청소 담당자 '{after_clean_name}'의 ID를 찾을 수 없음")

            if updates:
                notion.pages.update(page_id=page_id, properties=updates)
                name = props["예약자명"]["title"][0]["text"]["content"]
                print(f"✅ {name} → 앞: {before_clean_name}, 뒷: {after_clean_name}")

        except Exception as e:
            print(f"⚠️ 오류 발생 (ID: {page_id}): {e}")

if __name__ == "__main__":
    assign_cleaners()
