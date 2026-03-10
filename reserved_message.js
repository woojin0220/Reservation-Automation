require('dotenv').config();
const { SolapiMessageService } = require("solapi");

const messageService = new SolapiMessageService(
  process.env.SOLAPI_API_KEY,
  process.env.SOLAPI_API_SECRET
);

async function getReservedMessages() {
  try {
    const result = await messageService.getMessages({
      status: 'SCHEDULED',
      limit: 100,
      startDate: '2025-07-01T00:00:00Z',
      endDate: '2025-07-10T00:00:00Z'
    });

    // 👉 구조가 이상할 경우 대비해 로그 출력
    console.log("🔍 Raw response:", JSON.stringify(result, null, 2));

    // ✅ messageService.getMessages() 결과 구조 보장 안 됨 → 직접 확인
    const messages = result?.data ?? result?.messages ?? result ?? [];

    if (!Array.isArray(messages)) {
      console.error("❌ 메시지 배열이 아님:", messages);
      return;
    }

    console.log(`✅ 예약 메시지 수: ${messages.length}`);
    for (const msg of messages) {
      console.log('-----------------------------');
      console.log(`To: ${msg.to}`);
      console.log(`Scheduled Date: ${msg.scheduledDate}`);
      console.log(`Text: ${msg.text}`);
      console.log(`Status: ${msg.status}`);
    }
  } catch (err) {
    console.error('❌ 오류 발생:', err);
  }
}

getReservedMessages();
