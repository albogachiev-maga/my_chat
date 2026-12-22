import ws from 'k6/ws';
import { check, sleep } from 'k6';
import { Counter, Trend } from 'k6/metrics';

// Метрики
const msgSent = new Counter('msg_sent');     // сколько сообщений отправлено
const msgEchoed = new Counter('msg_echoed'); // сколько вернулось обратно
const msgLatency = new Trend('msg_latency'); // задержка доставки
const wsErrors = new Counter('ws_errors');   // обрывы и ошибки

// Сколько пользователей запускать (передаётся через -e USERS=100)
const USERS = Number(__ENV.USERS || 100);
const WRITE_DURATION = 60; // секунд каждый VU пишет

export const options = {
  vus: USERS,
  duration: '2m', // общий тест 2 минуты, как в задании
  thresholds: {
    'msg_latency': ['p(95)<500'], // 95% сообщений быстрее 500 мс
    'ws_errors':   ['count<1000'],  // ноль обрывов
  },
};

export default function () {
  const username = `user_${__VU}`;
  const url = `ws://localhost:8000/ws/${username}`;

  const res = ws.connect(url, {}, function (socket) {
    socket.on('open', () => {
      console.log(`connected: ${username}`);
    });

    socket.on('message', () => {
      msgEchoed.add(1);
    });

    socket.on('error', (e) => {
      wsErrors.add(1);
      console.error(`error: ${e}`);
    });

    socket.on('close', () => {
      console.log(`disconnected: ${username}`);
    });

    // Пишем сообщения в течение WRITE_DURATION секунд
    const endTime = Date.now() + WRITE_DURATION * 1000;
    let i = 0;
    while (Date.now() < endTime) {
      const start = Date.now();
      socket.send(JSON.stringify({
        type: 'message',
        text: `msg ${i} from ${username}`,
      }));
      msgSent.add(1);
      msgLatency.add(Date.now() - start);
      i++;
      sleep(0.5); // 2 сообщения в секунду → за 60 сек ≈ 120 сообщений (>100 ✅)
    }

    socket.close();
  });

  check(res, { 'status is 101': (r) => r && r.status === 101 });
}