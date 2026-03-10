require('dotenv').config();
const axios = require('axios');
const crypto = require('crypto');

const apiKey = process.env.SOLAPI_API_KEY;
const apiSecret = process.env.SOLAPI_API_SECRET;

// 🔹 ISO8601 범위 설정 (예: 오늘 기준 ±1년)
const startDate = new Date('2024-07-01T00:00:00Z').toISOString();
const endDate = new Date('2026-07-01T00:00:00Z').toISOString();

async function getScheduledGroupIds() {
  try {
    const res = await axios.get('https://api.solapi.com/messages/v4/list', {
      headers: makeAuthHeaders(),
      params: {
        status: 'SCHEDULED',
        startDate,
        endDate,
        limit: 1000, // 최대 1000개까지 조회
      }
    });

    const messages = res.data?.data || [];
    const groupIds = [...new Set(messages.map(m => m.groupId).filter(Boolean))];
    console.log(`✅ 예약 메시지 수: ${messages.length}`);
    console.log(`✅ 고유 groupId 수: ${groupIds.length}`);
    return groupIds;
  } catch (err) {
    console.error('❌ 메시지 조회 실패:', err.response?.data || err);
    return [];
  }
}

async function deleteGroup(groupId) {
  try {
    await axios.delete(`https://api.solapi.com/messages/v4/groups/${groupId}`, {
      headers: makeAuthHeaders(),
    });
    console.log(`🗑️  그룹 ${groupId} 삭제 완료`);
  } catch (err) {
    console.error(`❌ 그룹 ${groupId} 삭제 실패:`, err.response?.data || err);
  }
}

async function deleteAllReservedMessages() {
  const groupIds = await getScheduledGroupIds();
  for (const groupId of groupIds) {
    await deleteGroup(groupId);
  }
}

deleteAllReservedMessages();
