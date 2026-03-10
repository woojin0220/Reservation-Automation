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
    "User1": "dummy-id-1",
    "User2": "dummy-id-2",
    "User3": "dummy-id-3",
}

# ✅ 청소 당번표 (요일별 시간대 → 담당자 이름)
CLEANING_SCHEDULE = {
    "월요일": {
        (0, 11): "User1",
        (11, 16): "User1",
        (16, 20): "User1",
        (20, 24): "User2",
    },
    "화요일": {
        (0, 11): "User3",
        (11, 16): "User3",
        (16, 20): "User3",
        (20, 24): "User1",
    },
    # Add other days as needed...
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
